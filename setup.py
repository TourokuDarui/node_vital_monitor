import os
from glob import glob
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
        # Launchファイルをインストール先へコピーする設定を追加
        (os.path.join('share', package_name, 'launch'),
            glob(os.path.join('launch', '*.launch.py'))),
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
            'dummy_heavy_node = node_vital_monitor.dummy_heavy_node:main',
        ],
    },
)
