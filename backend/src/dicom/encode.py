"""Small image helpers for uploads."""

import base64

import cv2
import numpy as np


def cv2_to_base64(img_bgr: np.ndarray) -> str:
    ok, buffer = cv2.imencode(".png", img_bgr)
    if not ok:
        raise ValueError("Failed to encode image buffer to Base64.")
    return "data:image/png;base64," + base64.b64encode(buffer).decode("ascii")


def black_out_header(img: np.ndarray, top: float = 0.12) -> np.ndarray:
    """Black out the top strip, where scanners print names and dates."""
    out = img.copy()
    out[: int(img.shape[0] * top)] = 0
    return out
