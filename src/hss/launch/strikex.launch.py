from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([

        # ───── Camera senders ────────────────────────────────
        Node(
            package='hss',
            executable='camera_sender_node',
            name='camera_sender_0',
            parameters=[{
                'camera_id': 0,
                'device_path': '/dev/video0',
                'pc_ip': '192.168.137.1',
                'pc_port': 7000,
            }],
            output='screen',
        ),

        Node(
            package='hss',
            executable='camera_sender_node',
            name='camera_sender_1',
            parameters=[{
                'camera_id': 1,
                'device_path': '/dev/video2',
                'pc_ip': '192.168.137.1',
                'pc_port': 7001,
            }],
            output='screen',
        ),

        # ───── Vision bridge ──────────────────────────────────
        Node(
            package='hss',
            executable='vision_udp_bridge',
            name='vision_udp_bridge',
            output='screen',
        ),

        # ───── ESP32 bridge ───────────────────────────────────
        Node(
            package='hss',
            executable='esp32_communication_node',
            name='esp32_communication_node',
            output='screen',
        ),

        # ───── Managers ────────────────────────────────────────
        Node(
            package='hss',
            executable='mission_manager',
            name='mission_manager',
            output='screen',
        ),

        Node(
            package='hss',
            executable='safety_manager',
            name='safety_manager',
            output='screen',
        ),

        Node(
            package='hss',
            executable='topic_advertiser',
            name='topic_advertiser',
            output='screen',
        ),

        # ───── RosBridge (system Python, no venv needed now) ──
        ExecuteProcess(
            cmd=[
                'ros2', 'launch', 'rosbridge_server',
                'rosbridge_websocket_launch.xml'
            ],
            output='screen',
        ),

    ])