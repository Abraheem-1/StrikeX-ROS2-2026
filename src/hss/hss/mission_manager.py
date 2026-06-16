import json

import rclpy
from rclpy.node import Node

from std_msgs.msg import String


VALID_MODES = {'Manuel', 'Yarı-Otomatik', 'Tam Otomatik'}
DEFAULT_MODE = 'Manuel'


class MissionManager(Node):
    """
    Bridges high-level GUI operation commands to system state.

    Subscriptions:
        /operation/create     String (JSON)  -> stores operation config
        /operation/activate    String (JSON)  -> activates mode

    Publications:
        /system/active_mode    String  -> consumed by esp32_communication_node
    """

    def __init__(self):
        super().__init__('mission_manager')

        self.operations = {}
        self.active_operation = None

        self.active_mode_pub = self.create_publisher(
            String, '/system/active_mode', 10
        )

        self.create_subscription(
            String, '/operation/create',
            self.operation_create_callback, 10
        )

        self.create_subscription(
            String, '/operation/activate',
            self.operation_activate_callback, 10
        )

        self.get_logger().info('Mission Manager started')

    def operation_create_callback(self, msg):
        try:
            data = json.loads(msg.data)
        except json.JSONDecodeError:
            self.get_logger().error(
                f'Invalid JSON on /operation/create: {msg.data}'
            )
            return

        name = data.get('name', '')
        if not name:
            self.get_logger().warning(
                'Received /operation/create with no name, ignoring'
            )
            return

        self.operations[name] = data
        self.get_logger().info(f'Operation created: {name}')

    def operation_activate_callback(self, msg):
        try:
            data = json.loads(msg.data)
        except json.JSONDecodeError:
            self.get_logger().error(
                f'Invalid JSON on /operation/activate: {msg.data}'
            )
            return

        name = data.get('name', '')
        mode = data.get('operation_mode', '')

        if mode not in VALID_MODES:
            self.get_logger().warning(
                f'Unknown operation_mode "{mode}", '
                f'defaulting to {DEFAULT_MODE}'
            )
            mode = DEFAULT_MODE

        self.active_operation = data

        mode_msg = String()
        mode_msg.data = mode
        self.active_mode_pub.publish(mode_msg)

        self.get_logger().info(
            f'Operation activated: {name} -> mode={mode}'
        )


def main(args=None):
    rclpy.init(args=args)
    node = MissionManager()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()