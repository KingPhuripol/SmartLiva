"""Fat / no-fat reader (experimental): DINOv3-S with a linear head, run with ONNX Runtime.

Trained on 55 biopsy-labelled patients. Results and limits: weights/app/fat_dinov3s.json.
"""

from typing import Any, Dict

import cv2
import numpy as np

from src.config import FAT_WEIGHTS_PATH
from src.onnx_model import session

HEADLINES = {"Positive": "น่าจะมีไขมัน", "Negative": "ไม่น่าจะมีไขมัน"}


def preprocess(gray: np.ndarray) -> np.ndarray:
    """The crop used in training. It cuts off most of the text around the scan."""
    h, w = gray.shape
    crop = gray[int(0.12 * h) : int(0.95 * h), int(0.08 * w) : int(0.92 * w)]
    return cv2.resize(crop, (256, 256), interpolation=cv2.INTER_AREA).astype(np.float32)[None, None]


def evaluate_steatosis(gray: np.ndarray) -> Dict[str, Any]:
    if not FAT_WEIGHTS_PATH.exists():
        return {"error": "ไม่พบไฟล์โมเดลไขมัน จึงประเมินไขมันไม่ได้"}
    score = float(session(FAT_WEIGHTS_PATH).run(None, {"image": preprocess(gray)})[0][0])
    value = "Positive" if score >= 0 else "Negative"  # the cut-off is already subtracted in the model
    return {
        "value": value,
        "headline": HEADLINES[value],
        "score": round(score, 3),
        "rationale": f"โมเดลจำแนกจากภาพรวม คะแนน{'ถึง' if score >= 0 else 'ไม่ถึง'}จุดตัด ({score:+.2f} จากจุดตัด 0) ไม่ได้บอกระดับ S0–S3",
    }
