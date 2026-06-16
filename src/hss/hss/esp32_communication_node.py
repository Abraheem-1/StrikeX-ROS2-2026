import rclpy
from rclpy.node import Node

from std_msgs.msg import Float32, Float32MultiArray, Bool, String
from geometry_msgs.msg import Twist

import serial
import json
import time


class ESP32CommunicationNode(Node):
    """
    Single bridge between ROS2 and the ESP32 over serial.

    Outbound packet (JSON, newline-terminated, 50 Hz):
        ex, ey                   ← /vision/error
        angular_y, angular_z     ← /navigation/cmd_vel
        fire                     ← /fire/command (one-shot)
        tracking                 ← /system/track_command
        emergency                ← /system/emergency_stop
        mode                     ← /system/active_mode
        kp_yaw .. kd_pitch       ← /pid/update (sent once per change)

    Inbound packet (JSON, newline-terminated, 50 Hz):
        yaw_angle    → /gun/current_direction
        pitch_angle  → /gun/elevation_angle
        log, log_level → /system/logs
    """

    def __init__(self):
        super().__init__('esp32_communication_node')

        # ───── State commanded toward the ESP32 ─────────────────
        self.ex = 0.0
        self.ey = 0.0
        self.angular_y = 0.0
        self.angular_z = 0.0
        self.fire = False           # one-shot, cleared after sending
        self.tracking = False
        self.emergency = False
        self.mode = 'Manuel'

        # PID gains — only sent to ESP32 when changed
        self.pending_pid = None

        # Staleness tracking — zero out commands if upstream goes silent
        self.last_error_time = 0.0
        self.last_cmd_vel_time = 0.0
        self.error_timeout = 1.0
        self.cmd_vel_timeout = 0.5

        # ───── Publishers ───────────────────────────────────────
        self.direction_pub = self.create_publisher(Float32, '/gun/current_direction', 10)
        self.elevation_pub = self.create_publisher(Float32, '/gun/elevation_angle', 10)
        self.logs_pub = self.create_publisher(String, '/system/logs', 10)

        # ───── Subscribers ──────────────────────────────────────
        self.create_subscription(Float32MultiArray, '/vision/error',
                                 self.error_callback, 10)
        self.create_subscription(Twist, '/navigation/cmd_vel',
                                 self.cmd_vel_callback, 10)
        self.create_subscription(Bool, '/fire/command',
                                 self.fire_callback, 10)
        self.create_subscription(Bool, '/system/track_command',
                                 self.track_callback, 10)
        self.create_subscription(Bool, '/system/emergency_stop',
                                 self.emergency_callback, 10)
        self.create_subscription(String, '/system/active_mode',
                                 self.mode_callback, 10)
        self.create_subscription(Float32MultiArray, '/pid/update',
                                 self.pid_callback, 10)

        # ───── Serial ───────────────────────────────────────────
        self.serial = None
        self.last_serial_retry = 0.0        # ← add this line
        self.serial_retry_interval = 3.0    # ← add this line
        self.connect_serial()

        # ───── Timers ───────────────────────────────────────────
        self.create_timer(0.02,  self.send_to_esp32)   # 50 Hz outbound
        self.create_timer(0.005, self.read_serial)     # 200 Hz read poll

        self.get_logger().info('ESP32 Communication Node started')

    # ─── Log helper ─────────────────────────────────────────────
    def publish_log(self, level: str, text: str):
        """Publish to /system/logs and echo to local ROS logger."""
        msg = String()
        msg.data = json.dumps({'level': level, 'content': text})
        self.logs_pub.publish(msg)

        level = level.upper()
        if level == 'ERROR':
            self.get_logger().error(text)
        elif level == 'WARNING' or level == 'WARN':
            self.get_logger().warn(text)
        else:
            self.get_logger().info(text)

    # ─── Serial setup ───────────────────────────────────────────
    def connect_serial(self):
        try:
            self.serial = serial.Serial('/dev/ttyACM0', 115200, timeout=0.01)
            self.publish_log('INFO', 'ESP32 connected on /dev/ttyACM0')
            self.get_logger().info('ESP32 connected')
        except Exception as e:
            self.publish_log('WARNING', f'ESP32 not connected: {e}')
            self.serial = None

    # ─── Subscriber callbacks ───────────────────────────────────
    def error_callback(self, msg):
        if len(msg.data) >= 2:
            self.ex = float(msg.data[0])
            self.ey = float(msg.data[1])
            self.last_error_time = time.time()

    def cmd_vel_callback(self, msg):
        self.angular_z = float(msg.angular.z)
        self.angular_y = float(msg.angular.y)
        self.last_cmd_vel_time = time.time()

    def fire_callback(self, msg):
        if msg.data:
            self.fire = True   # latched until next send

    def track_callback(self, msg):
        self.tracking = bool(msg.data)

    def emergency_callback(self, msg):
        self.emergency = bool(msg.data)

    def mode_callback(self, msg):
        self.mode = msg.data or 'Manuel'

    def pid_callback(self, msg):
        if len(msg.data) >= 6:
            self.pending_pid = {
                'kp_yaw':   float(msg.data[0]),
                'ki_yaw':   float(msg.data[1]),
                'kd_yaw':   float(msg.data[2]),
                'kp_pitch': float(msg.data[3]),
                'ki_pitch': float(msg.data[4]),
                'kd_pitch': float(msg.data[5]),
            }

    # ─── Periodic send ──────────────────────────────────────────
    def send_to_esp32(self):
        if self.serial is None:
            now = time.time()
            if now - self.last_serial_retry >= self.serial_retry_interval:
                self.last_serial_retry = now
                self.connect_serial()
            return

        now = time.time()

        # Zero stale inputs so the firmware doesn't cling to old commands
        if now - self.last_error_time > self.error_timeout:
            self.ex = 0.0
            self.ey = 0.0
        if now - self.last_cmd_vel_time > self.cmd_vel_timeout:
            self.angular_y = 0.0
            self.angular_z = 0.0

        packet = {
            'ex':        self.ex,
            'ey':        self.ey,
            'angular_y': self.angular_y,
            'angular_z': self.angular_z,
            'fire':      self.fire,
            'tracking':  self.tracking,
            'emergency': self.emergency,
            'mode':      self.mode,
        }

        if self.pending_pid is not None:
            packet.update(self.pending_pid)
            self.pending_pid = None

        # Fire is one-shot — clear after sending
        self.fire = False

        try:
            line = json.dumps(packet) + '\n'
            self.serial.write(line.encode())
        except Exception as e:
            self.publish_log('ERROR', f'Serial send failed: {e}')
            self.serial = None

    # ─── Periodic read ──────────────────────────────────────────
    def read_serial(self):
        if self.serial is None:
            return
        try:
            while self.serial.in_waiting > 0:
                line = self.serial.readline().decode(errors='ignore').strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if 'yaw_angle' in data:
                    msg = Float32()
                    msg.data = float(data['yaw_angle'])
                    self.direction_pub.publish(msg)

                if 'pitch_angle' in data:
                    msg = Float32()
                    msg.data = float(data['pitch_angle'])
                    self.elevation_pub.publish(msg)

                if 'log' in data:
                    level = data.get('log_level', 'INFO')
                    self.publish_log(level, str(data['log']))

        except Exception as e:
            self.publish_log('ERROR', f'Serial read error: {e}')
            self.serial = None


def main(args=None):
    rclpy.init(args=args)
    node = ESP32CommunicationNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()