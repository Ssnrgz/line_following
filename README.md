# line_following — Şerit Takibi ve Dur İşareti (ROS 2)

[![CI](https://github.com/Ssnrgz/line_following/actions/workflows/ci.yml/badge.svg)](https://github.com/Ssnrgz/line_following/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

TurtleBot3 Waffle'ın kamerasıyla beyaz şerit takibi yapan ve kırmızı kare "dur" işaretini görünce duran ROS 2 Humble paketi (`serit_tespit`).

▶ Çalışma videosu: <https://youtu.be/Z0W_d7753Bw> · Ayrıntılı rapor: [docs/RAPOR.md](docs/RAPOR.md)

*English summary below.*

## Mimari

```
/camera/image_raw ─┬─► lane_node ──────► /vision/lane_error   (Float32, NaN = çizgi yok) ─┐
                   └─► stop_sign_node ─► /vision/stop_detected (Bool) ─────────────────────┤
                                                                                           ▼
                                                     lane_follow_controller ─► /cmd_vel (20 Hz)
```

| Dosya | Görev |
| --- | --- |
| `serit_tespit/vision.py` | Şerit ve dur işareti tespiti (saf OpenCV, ROS'tan bağımsız) |
| `serit_tespit/control.py` | Kontrol kuralı (saf Python, ROS'tan bağımsız) |
| `serit_tespit/tespit.py`, `tespit_dur.py`, `serit_takip_kontrol.py` | Bu fonksiyonları çağıran ince ROS düğümleri |
| `config/serit_takip.yaml` | Tüm ayarlar (eşikler, kazanç, hız, zaman aşımı) |

## Güvenlik davranışı

Kontrolcü emin olmadığı her durumda robotu durdurur:

| Durum | Komut |
| --- | --- |
| Çizgi görünüyor | `speed` ile ilerle, `kp · hata` ile dön (`max_angular` ile sınırlı) |
| Çizgi görünmüyor (`NaN`) | **dur** |
| Dur işareti görünüyor | **dur** |
| Kamera / görüntü düğümü `input_timeout` (0,5 s) süresince veri göndermedi | **dur** |
| Düğüm kapanırken | son komut olarak sıfır hız yayınlanır |

v1'de çizgi kaybolduğunda hata `0.0` gönderiliyordu; kontrolcü bunu "tam ortadasın" olarak okuyup robotu dümdüz sürüyordu. Kamera kesildiğinde de son komut sonsuza kadar uygulanıyordu. Bu iki durum artık testlerle güvence altında.

## Çalıştırma

```bash
colcon build --packages-select serit_tespit && source install/setup.bash

# Gazebo + TurtleBot3 + düğümler (gerekli: sudo apt install ros-humble-turtlebot3-gazebo)
export TURTLEBOT3_MODEL=waffle
ros2 launch serit_tespit serit_tespit_ilerle.launch.py

# Yalnızca düğümler (gerçek robot ya da kendi simülasyonunuz)
ros2 launch serit_tespit serit_takip.launch.py
```

Görüntü penceresi açılmaz; ekranı olmayan bir robotta da çalışır. Hata ayıklama görüntüleri `/lane_node/debug_image` ve `/stop_sign_node/debug_image` topic'lerinde yayınlanır (`rqt_image_view` ile izlenebilir). Bu görüntüler yalnızca bir abone varsa üretilir. Masaüstünde pencere istenirse `show_window:=true` verilebilir.

## Testler

```bash
colcon test --packages-select serit_tespit && colcon test-result --verbose
```

Sentetik görüntülerle tespit testleri (ortada/solda/sağda çizgi, gürültü, ROI dışı, kare ve kare olmayan kırmızı şekiller) ve kontrol kuralı testleri (çizgi kaybı, dur işareti, bayat veya hiç gelmeyen veri, doyum) çalışır. flake8 ve pep257 denetimleri de aynı komutta yürür. Her PR'da GitHub Actions bunları `ros:humble` konteynerinde çalıştırır.

---

## English summary

ROS 2 Humble lane following for TurtleBot3 with red-square stop-sign detection.

- **Design:** Detection (`vision.py`) and the control law (`control.py`) are pure functions, unit-tested with synthetic images. The ROS nodes are thin wrappers configured from `config/serit_takip.yaml`.
- **Safety:** The controller stops whenever it is unsure: the line is lost (published as `NaN`, not `0.0`), a stop sign is in view, or vision data is missing or stale. It publishes zero velocity on shutdown.
- **Headless:** No OpenCV windows by default. Debug images go to `~/debug_image` and are only drawn when someone subscribes.
- **CI:** Every PR runs the build, the unit tests, flake8 and pep257.
