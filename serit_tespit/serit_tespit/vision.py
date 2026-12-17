"""Lane and stop-sign detection on BGR images, independent of ROS (unit-tested)."""

from dataclasses import dataclass
from typing import Optional, Tuple

import cv2
import numpy as np


@dataclass(frozen=True)
class LaneParams:
    """Tuning for the white-line detector."""

    roi_top: float = 0.65       # region of interest, as a fraction of image height
    roi_bottom: float = 0.90
    white_threshold: int = 170  # grey level above which a pixel counts as line
    min_area: float = 300.0     # smaller blobs are treated as noise (px^2)


@dataclass(frozen=True)
class LaneResult:
    """A detected line: normalised error plus geometry for debug drawing."""

    error: float                # in [-1, 1]; positive when the line is left of centre
    centroid: Tuple[int, int]   # (x, y) in full-image pixels
    contour: np.ndarray         # in full-image pixels


@dataclass(frozen=True)
class StopSignParams:
    """Tuning for the red square stop-sign detector."""

    min_area: float = 2500.0    # px^2
    min_aspect: float = 0.75    # width / height accepted as "square"
    max_aspect: float = 1.25
    min_saturation: int = 100
    min_value: int = 100


def find_lane(bgr: np.ndarray, p: LaneParams = LaneParams()) -> Optional[LaneResult]:
    """
    Return the largest bright blob in the ROI, or None when no line is visible.

    None is deliberately different from an error of 0.0: "no line" must not be mistaken
    for "perfectly centred" by the controller.
    """
    if bgr is None or bgr.ndim != 3 or bgr.shape[0] == 0 or bgr.shape[1] == 0:
        return None
    if not 0.0 <= p.roi_top < p.roi_bottom <= 1.0:
        raise ValueError('need 0 <= roi_top < roi_bottom <= 1')

    h, w = bgr.shape[:2]
    top, bottom = int(h * p.roi_top), int(h * p.roi_bottom)
    if bottom <= top:
        return None
    gray = cv2.cvtColor(bgr[top:bottom], cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, p.white_threshold, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    contour = max(contours, key=cv2.contourArea)
    if cv2.contourArea(contour) < p.min_area:
        return None
    m = cv2.moments(contour)
    if m['m00'] <= 0:
        return None
    cx = m['m10'] / m['m00']
    cy = m['m01'] / m['m00']
    half = w / 2.0
    error = float(np.clip((half - cx) / half, -1.0, 1.0))
    return LaneResult(
        error=error,
        centroid=(int(round(cx)), int(round(cy)) + top),
        contour=contour + np.array([[[0, top]]], dtype=contour.dtype),
    )


def find_stop_sign(
    bgr: np.ndarray, p: StopSignParams = StopSignParams()
) -> Optional[Tuple[int, int, int, int]]:
    """Return the bounding box (x, y, w, h) of a large red square, or None."""
    if bgr is None or bgr.ndim != 3 or bgr.size == 0:
        return None
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    # Red wraps around hue 0 in OpenCV's 0..179 hue range.
    low = cv2.inRange(hsv, (0, p.min_saturation, p.min_value), (10, 255, 255))
    high = cv2.inRange(hsv, (160, p.min_saturation, p.min_value), (179, 255, 255))
    mask = cv2.morphologyEx(cv2.bitwise_or(low, high), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        if cv2.contourArea(contour) < p.min_area:
            break
        x, y, w, h = cv2.boundingRect(contour)
        if h > 0 and p.min_aspect < w / h < p.max_aspect:
            return x, y, w, h
    return None
