import socket

import cv2
import rclpy
from rclpy.node import Node

from hss.network.packetizer import Packetizer


class CameraSenderNode(Node):
    """
    Streams JPEG-encoded camera frames over UDP to the PC.

    Parameters:
        camera_id    int     - identifies this camera in the packet header
        device_path  string  - V4L2 device path, e.g. /dev/video0
        pc_ip        string  - destination IP on the PC
        pc_port      int     - destination UDP port
        jpeg_quality int     - JPEG compression quality (0-100)
    """

    def __init__(self):
        super().__init__('camera_sender_node')

        self.declare_parameter('camera_id', 0)
        self.declare_parameter('device_path', '/dev/video0')
        self.declare_parameter('pc_ip', '192.168.137.1')
        self.declare_parameter('pc_port', 7000)
        self.declare_parameter('jpeg_quality', 70)

        self.camera_id = self.get_parameter('camera_id').value
        self.device_path = self.get_parameter('device_path').value
        self.pc_ip = self.get_parameter('pc_ip').value
        self.pc_port = self.get_parameter('pc_port').value
        self.jpeg_quality = self.get_parameter('jpeg_quality').value

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        self.cap = cv2.VideoCapture(self.device_path, cv2.CAP_V4L2)

        if not self.cap.isOpened():
            self.get_logger().error(
                f'Failed to open camera at {self.device_path}'
            )
        else:
            self.get_logger().info(
                f'Camera {self.camera_id} streaming from '
                f'{self.device_path} -> {self.pc_ip}:{self.pc_port}'
            )

        self.frame_id = 0

        # Run as fast as the camera allows, non-blocking via timer
        self.create_timer(0.001, self.send_frame)

    def send_frame(self):
        ret, frame = self.cap.read()

        if not ret:
            return

        _, jpeg = cv2.imencode(
            '.jpg',
            frame,
            [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality]
        )

        jpeg_bytes = jpeg.tobytes()

        packets = Packetizer.packetize(
            camera_id=self.camera_id,
            frame_id=self.frame_id,
            jpeg_bytes=jpeg_bytes
        )

        for packet in packets:
            self.sock.sendto(packet, (self.pc_ip, self.pc_port))

        self.frame_id += 1


def main(args=None):
    rclpy.init(args=args)
    node = CameraSenderNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()