Çalışma anı && Working moment: https://youtu.be/Z0W_d7753Bw


Belirlenen "dur" nesnesi konumundan bağımsız olarak, robot nesneyi algıladığı anda duracaktır.

---------------

Regardless of the position of the specified "stop" object, the robot will stop the moment it detects the object.


## Kurulum ve çalıştırma / Build and run

ROS 2 Humble, `turtlebot3_gazebo` ve `gazebo_ros` gerekir. `serit_tespit` klasörünü workspace'inizin `src/` dizinine koyun.
*Requires ROS 2 Humble, `turtlebot3_gazebo` and `gazebo_ros`. Put `serit_tespit` into your workspace's `src/`.*

```bash
colcon build --packages-select serit_tespit
source install/setup.bash
export TURTLEBOT3_MODEL=waffle
ros2 launch serit_tespit serit_tespit_ilerle.launch.py
# ayrı terminallerde / in separate terminals
ros2 run serit_tespit tespit
ros2 run serit_tespit tespit_dur
ros2 run serit_tespit serit_takip_kontrol
```

Şerit `lane_timeout` (varsayılan 0.5 s) boyunca görülmezse robot durur.
*The robot stops when the lane has not been seen for `lane_timeout` (default 0.5 s).*

## Üçüncü taraf kod / Third-party code

`launch/` altındaki dosya ROBOTIS TurtleBot3 örneğinden uyarlanmıştır ve Apache-2.0 lisansını korur.
*The file in `launch/` is adapted from ROBOTIS TurtleBot3 and remains under Apache-2.0.*
