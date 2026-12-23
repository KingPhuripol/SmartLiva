"""Fibrosis reader: five ResNet-18 folds in one ONNX file, trained against FibroScan.

It answers with a risk group. In cross-validation the predicted stiffness was squeezed toward the
mean, so a cirrhotic liver could read as F0. Ranking held up, so each group carries the share of
F2 or higher that was really seen in it.
"""

import json
import logging
from functools import lru_cache
from typing import Any, Dict, Optional, Tuple

import cv2
import numpy as np

from src.config import FIBROSIS_PATH
from src.models.fibrosis.preprocess import apply_roi, clean_mask, liver_roi_bbox
from src.onnx_model import normalize, session

logger = logging.getLogger("SmartLiva.Specialists.Fibrosis")
STAGES = ("F0", "F1", "F2", "F3", "F4")
VIEWS = ("Intercostal", "Liver/RK", "Subcostal_hepatic_vein")  # anything else is "unknown", index 3


@lru_cache(maxsize=1)
def _card() -> Dict[str, Any]:
    return json.loads(FIBROSIS_PATH.with_suffix(".json").read_text(encoding="utf-8"))


def predict(gray: np.ndarray, mask: np.ndarray, view: Optional[str] = None) -> Tuple[np.ndarray, float]:
    """P(stage >= F1, F2, F3, F4) and log kPa, averaged over folds and mirror images."""
    size = _card()["img_size"]
    roi = apply_roi(gray, mask, _card()["input_mode"])
    roi = cv2.resize(roi, (size, size), interpolation=cv2.INTER_AREA if max(roi.shape) > size else cv2.INTER_LINEAR)
    index = VIEWS.index(view) if view in VIEWS else len(VIEWS)
    feed = {"image": normalize(np.repeat(roi[:, :, None], 3, 2)), "view": np.array([index], np.int64)}
    probs, log_kpa = session(FIBROSIS_PATH).run(None, feed)
    return probs[0], float(log_kpa[0])


def evaluate_fibrosis(gray: np.ndarray, mask: np.ndarray, view: Optional[str] = None) -> Dict[str, Any]:
    if not FIBROSIS_PATH.exists():
        return {"error": "ไม่พบไฟล์โมเดลพังผืด จึงประเมินพังผืดไม่ได้"}
    if not np.any(mask):
        return {"error": "หาขอบเขตตับไม่พบ จึงประเมินพังผืดไม่ได้"}
    try:
        probs, log_kpa = predict(gray, mask, view)
    except Exception as err:
        logger.exception("Fibrosis reader failed")
        return {"error": f"ประเมินพังผืดไม่สำเร็จ: {err}"}

    card, p2 = _card(), float(probs[1])
    group = card["risk_tier_stats"][int(np.searchsorted(card["risk_tier_bounds"], p2, side="right"))]
    stage = STAGES[int(np.searchsorted(card["cutoffs_log_kpa"], log_kpa, side="left"))]
    h, w = gray.shape
    x1, y1, x2, y2 = liver_roi_bbox(clean_mask(mask))
    return {
        "stage": stage,
        # Probability of the side of the F2 line the stage falls on.
        "confidence": round(p2 if stage in ("F2", "F3", "F4") else 1.0 - p2, 4),
        "risk_tier": group["label"],
        "regions": [
            {
                "regionId": "fib-patch-01",
                "shape": "box",
                "points": [[round(x1 / w, 4), round(y1 / h, 4)], [round(x2 / w, 4), round(y2 / h, 4)]],
                "label": "บริเวณที่ใช้ประเมินพังผืด",
                "confidence": None,
                "source": "fibrosis",
            }
        ],
        "rationale": (
            f"อยู่ในกลุ่มความเสี่ยง{group['label']} ในชุดทดสอบ กลุ่มนี้เป็น F2 ขึ้นไปจริง "
            f"{group['observed_ge_f2'] * 100:.0f}% จาก {group['n_exams']} ราย คะแนนมาจากภาพ ไม่ใช่ค่าที่วัดด้วย FibroScan"
        ),
    }
