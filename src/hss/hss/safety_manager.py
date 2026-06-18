import json

import rclpy
from rclpy.node import Node

from std_msgs.msg import Bool, String


class SafetyManager(Node):
    """
    Tracks safety-related system state from the GUI.

    Subscriptions:
        /system/emergency_stop   Bool            -> logs transitions
        /safety/forbidden_zones  String (JSON)   -> stores zone list

    Publications:
        /system/status/system    String (JSON)   -> status confirmation

    Note: emergency_stop is also consumed directly by
    esp32_communication_node for the actual hardware command.
    safety_manager does not sit in that critical path — it only
    tracks state for status reporting and future enforcement logic.
    """

    def __init__(self):
        super().__init__('safety_manager')

        self.emergency_active = False
        self.forbidden_zones = []

        self.status_pub = self.create_publisher(
            String, '/system/status/system', 10
        )

        self.create_subscription(
            Bool, '/system/emergency_stop',
            self.emergency_stop_callback, 10
        )

        self.create_subscription(
            String, '/safety/forbidden_zones',
            self.forbidden_zones_callback, 10
        )

        self.get_logger().info('Safety Manager started')

    def emergency_stop_callback(self, msg):
        new_state = bool(msg.data)

        if new_state != self.emergency_active:
            self.emergency_active = new_state
            self.get_logger().warning(
                f'Emergency stop {"ACTIVATED" if new_state else "CLEARED"}'
            )
            self.publish_status()

    def forbidden_zones_callback(self, msg):
        try:
            data = json.loads(msg.data)
        except json.JSONDecodeError:
            self.get_logger().error(
                f'Invalid JSON on /safety/forbidden_zones: {msg.data}'
            )
            return

        zones = data.get('zones', [])

        if not isinstance(zones, list):
            self.get_logger().error(
                f'"zones" field is not a list: {data}'
            )
            return

        self.forbidden_zones = zones
        self.get_logger().info(
            f'Forbidden zones updated: {len(zones)} zone(s) stored'
        )
        for i, zone in enumerate(zones):
            self.get_logger().info(f'  Zone {i}: {zone}')

        self.publish_status()

    def publish_status(self):
        status = {
            'emergency_stop': self.emergency_active,
            'forbidden_zone_count': len(self.forbidden_zones)
        }
        msg = String()
        msg.data = json.dumps(status)
        self.status_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = SafetyManager()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()