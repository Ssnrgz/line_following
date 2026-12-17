"""
Lane-following control law, independent of ROS (unit-tested).

Safety rule: whenever the controller is not sure where the line is, it stops.
"""

from dataclasses import dataclass
import math
from typing import Optional


@dataclass(frozen=True)
class ControllerParams:
    """Tuning for the proportional lane controller."""

    speed: float = 0.12          # forward speed while following (m/s)
    kp: float = 1.8              # angular gain (rad/s per unit of normalised error)
    dead_zone: float = 0.05      # errors smaller than this drive straight
    max_angular: float = 1.0     # rad/s
    input_timeout: float = 0.5   # s without fresh vision data before stopping


@dataclass(frozen=True)
class Command:
    """Velocity command plus a short reason, for logging."""

    linear: float
    angular: float
    reason: str


def compute_command(
    lane_error: Optional[float],
    lane_age: Optional[float],
    stop_detected: bool,
    stop_age: Optional[float],
    p: ControllerParams = ControllerParams(),
) -> Command:
    """
    Map the latest vision outputs (and how old they are, in seconds) to a velocity.

    ``lane_error`` is None or NaN when the line is not visible. An age of None means that
    input has never been received.
    """
    def stop(reason: str) -> Command:
        return Command(0.0, 0.0, reason)

    if lane_age is None:
        return stop('no lane data')
    if lane_age > p.input_timeout:
        return stop('lane data stale')
    if stop_age is None:
        return stop('no stop-sign data')
    if stop_age > p.input_timeout:
        return stop('stop-sign data stale')
    if stop_detected:
        return stop('stop sign')
    if lane_error is None or not math.isfinite(lane_error):
        return stop('line lost')

    if abs(lane_error) < p.dead_zone:
        return Command(p.speed, 0.0, 'following')
    angular = max(-p.max_angular, min(p.max_angular, p.kp * lane_error))
    return Command(p.speed, angular, 'following')
