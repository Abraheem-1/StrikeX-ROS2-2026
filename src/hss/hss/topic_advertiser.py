import rclpy
from rclpy.node import Node

from std_msgs.msg import Bool, String, Int32, Float32MultiArray, Float32
from geometry_msgs.msg import Twist


class TopicAdvertiser(Node):

    def __init__(self):
        super().__init__('topic_advertiser')

        # ───── Topics GUI subscribes to (publish to advertise) ──
        self.create_publisher(String, '/system/status', 10)
        self.create_publisher(Float32, '/target/range', 10)
        self.create_publisher(Float32, '/gun/current_direction', 10)
        self.create_publisher(Float32, '/gun/elevation_angle', 10)
        self.create_publisher(String, '/system/logs', 10)
        self.create_publisher(String, '/image_processed_base64', 10)
        self.create_publisher(String, '/system/status/system', 10)
        self.create_publisher(String, '/system/status/motor', 10)
        self.create_publisher(String, '/system/status/connection', 10)

        # ───── Topics GUI publishes to (subscribe to advertise) ─
        self.create_subscription(
            Bool, '/fire/command',
            lambda msg: None, 10)
        self.create_subscription(
            String, '/operation/create',
            lambda msg: None, 10)
        self.create_subscription(
            String, '/operation/activate',
            lambda msg: None, 10)
        self.create_subscription(
            String, '/manual/control',
            lambda msg: None, 10)
        self.create_subscription(
            String, '/safety/forbidden_zones',
            lambda msg: None, 10)
        self.create_subscription(
            Twist, '/navigation/cmd_vel',
            lambda msg: None, 10)
        self.create_subscription(
            Bool, '/system/track_command',
            lambda msg: None, 10)
        self.create_subscription(
            Bool, '/system/emergency_stop',
            lambda msg: None, 10)
        self.create_subscription(
            Int32, '/processing/sensitivity',
            lambda msg: None, 10)
        self.create_subscription(
            Float32MultiArray, '/pid/update',
            lambda msg: None, 10)

        self.get_logger().info('Topic advertiser running — all topics advertised')


def main(args=None):
    rclpy.init(args=args)
    node = TopicAdvertiser()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()