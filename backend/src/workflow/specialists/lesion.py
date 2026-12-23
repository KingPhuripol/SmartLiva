"""Focal lesion reader: RF-DETR-S, 8-bit, run with ONNX Runtime.

The cut-off and the measured results are in weights/app/lesion_rfdetr_s.json.
"""

import json
import logging
from functools import lru_cache
from typing import Any, Dict, Tuple

import cv2
import numpy as np
from PIL import Image

from src.config import LESION_CLASSES, LESION_WEIGHTS_PATH
from src.onnx_model import normalize, session

logger = logging.getLogger("SmartLiva.Specialists.Lesion")


@lru_cache(maxsize=1)
def _cutoff() -> float:
    return float(json.loads(LESION_WEIGHTS_PATH.with_suffix(".json").read_text(encoding="utf-8"))["cutoff"])


def predict(img: Image.Image) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Every candidate as corner boxes in 0..1, its best class, and that class's score."""
    x = normalize(np.asarray(img.convert("RGB").resize((512, 512), Image.BILINEAR)))
    dets, logits = session(LESION_WEIGHTS_PATH).run(None, {"input": x})[:2]
    c, half = dets[0, :, :2], dets[0, :, 2:] / 2
    scores = 1 / (1 + np.exp(-logits[0, :, : len(LESION_CLASSES)]))
    return np.clip(np.hstack([c - half, c + half]), 0, 1), scores.argmax(1), scores.max(1)


def select(boxes: np.ndarray, scores: np.ndarray, cutoff: float) -> np.ndarray:
    """Indexes at or above the cut-off, best first. Of two boxes on the same spot, only the better one stays."""
    keep = np.flatnonzero(scores >= cutoff)
    if not len(keep):
        return keep
    xywh = np.hstack([boxes[keep, :2], boxes[keep, 2:] - boxes[keep, :2]])
    return keep[np.asarray(cv2.dnn.NMSBoxes(xywh.tolist(), scores[keep].tolist(), 0.0, 0.7), int).ravel()]


def _touches(mask: np.ndarray, box: np.ndarray) -> bool:
    """Centre inside the liver outline, or at least a quarter of the box."""
    h, w = mask.shape
    x1, y1, x2, y2 = (box * [w, h, w, h]).astype(int)
    patch = mask[y1 : y2 + 1, x1 : x2 + 1]
    return bool(mask[min((y1 + y2) // 2, h - 1), min((x1 + x2) // 2, w - 1)] == 1 or (patch == 1).mean() >= 0.25)


def evaluate_lesions(img: Image.Image, mask: np.ndarray) -> Dict[str, Any]:
    if not LESION_WEIGHTS_PATH.exists():
        return {"error": "ไม่พบไฟล์โมเดลรอยโรค จึงหารอยโรคไม่ได้"}
    try:
        boxes, classes, scores = predict(img)
        picked = select(boxes, scores, _cutoff())
    except Exception as err:
        logger.exception("Lesion reader failed")
        return {"error": f"หารอยโรคไม่สำเร็จ: {err}"}

    findings, regions = [], []
    for n, i in enumerate(picked, 1):
        label, score = LESION_CLASSES[int(classes[i])], round(float(scores[i]), 4)
        x1, y1, x2, y2 = (round(float(v), 4) for v in boxes[i])
        region = f"les-region-{n:02d}"
        findings.append({"findingId": f"les-{n:02d}", "label": label, "confidence": score, "regionId": region})
        regions.append(
            {"regionId": region, "shape": "box", "points": [[x1, y1], [x2, y2]], "label": label, "confidence": score, "source": "lesion"}
        )

    if not findings:
        rationale = "ไม่มีตำแหน่งใดผ่านจุดตัดของโมเดล ซึ่งไม่ได้แปลว่าไม่มีรอยโรค"
    else:
        rationale = f"วงไว้ {len(findings)} ตำแหน่งจากภาพเดียว ควรดูร่วมกับภาพมุมอื่นก่อนสรุป"
        # Shown, not hidden: the model was measured without a liver filter, and the outline can miss a diseased edge.
        outside = sum(not _touches(mask, boxes[i]) for i in picked)
        if outside:
            rationale += f" มี {outside} ตำแหน่งอยู่นอกขอบเขตตับที่ระบบวาด"
    return {
        "findings": findings,
        "regions": regions,
        "confidence": max((f["confidence"] for f in findings), default=None),
        "rationale": rationale,
    }
