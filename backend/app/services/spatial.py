"""Spatial intelligence: pitch detection, calibration, homography, coordinate mapping."""
from __future__ import annotations

from typing import Any, Iterable

import cv2
import numpy as np


def detect_pitch_mask(image) -> np.ndarray:
    """Detect green pitch region via HSV color mask."""
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    # green range (tunable)
    lower = np.array([35, 40, 40])
    upper = np.array([85, 255, 255])
    mask = cv2.inRange(hsv, lower, upper)
    # clean
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    return mask


def pitch_corners_from_mask(mask) -> list[tuple[float, float]] | None:
    """Find 4 extreme corners of the pitch mask (approx). Returns None if unreliable."""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    largest = max(contours, key=cv2.contourArea)
    if cv2.contourArea(largest) < 0.1 * mask.shape[0] * mask.shape[1]:
        return None
    # approximate polygon
    peri = cv2.arcLength(largest, True)
    approx = cv2.approxPolyDP(largest, 0.02 * peri, True)
    if len(approx) < 4:
        # fallback: bounding rect corners
        x, y, w, h = cv2.boundingRect(largest)
        return [(float(x), float(y)), (float(x + w), float(y)), (float(x + w), float(y + h)), (float(x), float(y + h))]
    # take 4 extreme points
    pts = approx.reshape(-1, 2)
    # order: top-left, top-right, bottom-right, bottom-left
    s = pts.sum(axis=1)
    tl = pts[np.argmin(s)]
    br = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    tr = pts[np.argmin(diff)]
    bl = pts[np.argmax(diff)]
    return [(float(tl[0]), float(tl[1])), (float(tr[0]), float(tr[1])),
            (float(br[0]), float(br[1])), (float(bl[0]), float(bl[1]))]


def compute_homography(image_corners, pitch_corners) -> tuple[Any, float]:
    """Compute homography from image corners to pitch corners. Returns (H, confidence)."""
    if image_corners is None or len(image_corners) < 4:
        return None, 0.0
    src = np.array(image_corners, dtype=np.float32)
    dst = np.array(pitch_corners, dtype=np.float32)
    H, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
    if H is None:
        return None, 0.0
    # confidence based on inliers
    inliers = int(mask.sum()) if mask is not None else 0
    conf = min(1.0, inliers / max(len(image_corners), 1))
    return H, conf


def image_to_pitch(H, x_px, y_px) -> tuple[float | None, float | None]:
    """Map image pixel (x,y) to pitch (x_m, y_m) using homography. Returns None if H invalid."""
    if H is None:
        return None, None
    pt = np.array([[[float(x_px), float(y_px)]]], dtype=np.float32)
    mapped = cv2.perspectiveTransform(pt, H)
    xm, ym = float(mapped[0][0][0]), float(mapped[0][0][1])
    return xm, ym


def default_pitch_corners(pitch_length=105.0, pitch_width=68.0):
    return [(0.0, 0.0), (pitch_length, 0.0), (pitch_length, pitch_width), (0.0, pitch_width)]


def calibrate(image, pitch_length=105.0, pitch_width=68.0) -> dict:
    mask = detect_pitch_mask(image)
    corners = pitch_corners_from_mask(mask)
    pitch_corners = default_pitch_corners(pitch_length, pitch_width)
    H, conf = compute_homography(corners, pitch_corners)
    return {
        "image_corners": corners,
        "pitch_corners": pitch_corners,
        "homography": H.tolist() if H is not None else None,
        "confidence": conf,
        "is_valid": bool(H is not None and conf >= 0.5),
        "mask_coverage": float(mask.sum()) / (mask.shape[0] * mask.shape[1] * 255.0),
    }
