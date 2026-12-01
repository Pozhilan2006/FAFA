"""Clip generation from original video using FFmpeg (OpenCV fallback)."""
from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

import cv2

logger = logging.getLogger(__name__)


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def generate_clip_ffmpeg(video_path: Path, output_path: Path, start: float, end: float) -> tuple[bool, str | None]:
    duration = max(0.1, end - start)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-ss", f"{start:.3f}", "-i", str(video_path),
        "-t", f"{duration:.3f}", "-c:v", "libx264", "-preset", "fast",
        "-c:a", "aac", "-movflags", "+faststart", str(output_path),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if proc.returncode != 0:
            return False, (proc.stderr or "ffmpeg failed")[:500]
        return True, None
    except Exception as exc:
        return False, str(exc)


def generate_clip_opencv(video_path: Path, output_path: Path, start: float, end: float, fps_override: float | None = None) -> tuple[bool, str | None, float | None]:
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        return False, "Unable to open video", None
    try:
        source_fps = float(capture.get(cv2.CAP_PROP_FPS)) or 25.0
        if fps_override:
            source_fps = fps_override
        start_frame = int(start * source_fps)
        end_frame = int(end * source_fps)
        capture.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = None
        written = 0
        while True:
            pos = int(capture.get(cv2.CAP_PROP_POS_FRAMES))
            if pos > end_frame:
                break
            ok, frame = capture.read()
            if not ok or frame is None:
                break
            if writer is None:
                h, w = frame.shape[:2]
                output_path.parent.mkdir(parents=True, exist_ok=True)
                writer = cv2.VideoWriter(str(output_path), fourcc, source_fps, (w, h))
                if not writer.isOpened():
                    return False, "Unable to open writer", None
            writer.write(frame)
            written += 1
        if writer:
            writer.release()
        duration = written / source_fps if source_fps > 0 else None
        return True, None, duration
    except Exception as exc:
        return False, str(exc), None
    finally:
        capture.release()


def generate_clip(video_path: Path, output_path: Path, start: float, end: float) -> tuple[bool, str | None, float | None, str]:
    """Returns (success, error, duration, method)."""
    if ffmpeg_available():
        ok, err = generate_clip_ffmpeg(video_path, output_path, start, end)
        if ok:
            # verify duration
            cap = cv2.VideoCapture(str(output_path))
            dur = None
            if cap.isOpened():
                fps = cap.get(cv2.CAP_PROP_FPS) or 0
                frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
                dur = frames / fps if fps > 0 else None
                cap.release()
            return True, None, dur, "ffmpeg"
        # fall through to opencv
    ok, err, dur = generate_clip_opencv(video_path, output_path, start, end)
    if ok:
        return True, None, dur, "opencv"
    return False, err, None, "none"
