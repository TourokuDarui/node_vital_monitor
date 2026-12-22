from setuptools import find_packages, setup

package_name = 'node_vital_monitor'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Taisei Yamazaki',
    maintainer_email='user@example.com',
    description='Monitor ROS 2 node heartbeat, processing delay, and system load',
    license='BSD-3-Clause',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'vital_monitor = node_vital_monitor.vital_monitor:main',
        ],
    },
)
