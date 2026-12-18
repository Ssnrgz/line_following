from glob import glob
import os

from setuptools import find_packages, setup

package_name = 'serit_tespit'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'worlds'), glob('worlds/*.world')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Ssnrgz',
    maintainer_email='svvlnrgz@gmail.com',
    description='Camera-based lane following with stop-sign detection for TurtleBot3 (ROS 2).',
    license='Proprietary',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'tespit = serit_tespit.tespit:main',
            'tespit_dur = serit_tespit.tespit_dur:main',
            'serit_takip_kontrol = serit_tespit.serit_takip_kontrol:main',
        ],
    },
)
