from setuptools import find_packages, setup
import os
from glob import glob 

package_name = 'serit_tespit'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        
        (os.path.join('share', package_name, 'worlds'), glob('worlds/*.world')),

        (os.path.join('share', package_name, 'launch'), glob(os.path.join('launch', '*launch.py'))),
    ],
    
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Şevval Eymen Nergiz',
    maintainer_email='svvlnrgz@gmail.com',
    description='Lane following and stop-sign detection for TurtleBot3 in Gazebo (OpenCV, ROS 2 Humble)',
    license='All rights reserved',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'tespit= serit_tespit.tespit:main',
            'tespit_dur =serit_tespit.tespit_dur:main',
            'serit_takip_kontrol = serit_tespit.serit_takip_kontrol:main',
            
        ],
    },
)