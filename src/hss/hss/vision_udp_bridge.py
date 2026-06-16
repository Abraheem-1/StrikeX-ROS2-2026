import json
import socket

import rclpy
from rclpy.node import Node

from std_msgs.msg import Float32MultiArray
from std_msgs.msg import String


class VisionUdpBridge(Node):

    def __init__(self):
        super().__init__('vision_udp_bridge')

        # Compatibility topic for existing ESP32 node
        self.error_pub = self.create_publisher(
            Float32MultiArray,
            '/vision/error',
            10
        )

        # Future topic for Mission Manager
        self.target_pub = self.create_publisher(
            String,
            '/vision/target_json',
            10
        )

        self.sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM
        )

        self.sock.bind(("0.0.0.0", 5005))
        self.sock.setblocking(False)

        self.create_timer(
            0.01,
            self.receive_packet
        )

        self.get_logger().info(
            "Listening on UDP port 5005"
        )

    def receive_packet(self):

        try:

            data, addr = self.sock.recvfrom(1024)

            packet = json.loads(data.decode())

            error_x = float(packet["error_x"])
            error_y = float(packet["error_y"])

            error_msg = Float32MultiArray()
            error_msg.data = [
                error_x,
                error_y
            ]

            self.error_pub.publish(error_msg)

            target_msg = String()
            target_msg.data = json.dumps(packet)

            self.target_pub.publish(target_msg)

        except BlockingIOError:
            pass

        except Exception as e:
            self.get_logger().error(str(e))


def main(args=None):

    rclpy.init(args=args)

    node = VisionUdpBridge()

    rclpy.spin(node)

    node.destroy_node()

    rclpy.shutdown()


if __name__ == '__main__':
    main()