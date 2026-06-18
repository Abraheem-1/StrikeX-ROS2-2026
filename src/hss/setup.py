from setuptools import find_packages, setup

package_name = 'hss'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch',
            ['launch/strikex.launch.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='strikex',
    maintainer_email='strikex@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'vision_udp_bridge = hss.vision_udp_bridge:main',
            'esp32_communication_node = hss.esp32_communication_node:main',
            'topic_advertiser = hss.topic_advertiser:main',
            'mission_manager = hss.mission_manager:main',
            'safety_manager = hss.safety_manager:main',
            'camera_sender_node = hss.camera_sender_node:main',
        ],
    },
)
