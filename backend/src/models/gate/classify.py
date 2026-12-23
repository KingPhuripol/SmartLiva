"""Image quality check, then a 10-class organ classifier that answers UNCERTAIN when it is not sure."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import numpy as np
from PIL import Image

from src.config import ORGAN_GATE_PATH
from src.models.gate import quality_gate
from src.onnx_model import normalize, session

ROUTE: Dict[str, str] = {"liver": "liver_disease", "kidney": "kidney_stone"}
CONF_MIN: float = 0.55
ENTROPY_MAX: float = 1.30


@lru_cache(maxsize=1)
def _classes() -> List[str]:
    return json.loads(ORGAN_GATE_PATH.with_suffix(".json").read_text(encoding="utf-8"))["classes"]


def _probs(img: Image.Image) -> np.ndarray:
    gray = img.convert("L").convert("RGB").resize((224, 224), Image.BILINEAR)
    return session(ORGAN_GATE_PATH).run(None, {"image": normalize(np.asarray(gray))})[0][0]


def _ensure_pil(path_or_img: Union[str, Path, Image.Image, np.ndarray]) -> Image.Image:
    if isinstance(path_or_img, Image.Image):
        return path_or_img.convert("RGB")
    if isinstance(path_or_img, np.ndarray):
        if path_or_img.ndim == 2:
            return Image.fromarray(path_or_img).convert("RGB")
        return Image.fromarray(path_or_img).convert("RGB")
    return Image.open(str(path_or_img)).convert("RGB")


def classify(
    path_or_img: Union[str, Path, Image.Image, np.ndarray],
    filename: Optional[str] = None,
) -> Dict[str, Any]:
    """Execute quality check + 10-organ classification + abstain logic."""
    name = (
        filename
        or (Path(path_or_img).name if isinstance(path_or_img, (str, Path)) else "image.jpg")
    )

    # 1. Quality Assessment
    q = quality_gate.assess(path_or_img)
    if q["decision"] == "REJECT":
        v = "NOT_US" if any("physics" in r for r in q.get("reasons", [])) else "LOW_QUALITY"
        return {
            "path": name,
            "verdict": v,
            "is_liver_us": False,
            "confidence": None,
            "route": None,
            "quality": q["decision"],
            "q_score": q.get("quality"),
            "reasons": q.get("reasons"),
            "top3": [],
        }

    # 2. Organ Classification
    classes = _classes()
    img_pil = _ensure_pil(path_or_img)
    p = _probs(img_pil)
    top = int(p.argmax())
    conf = float(p[top])
    ent = float(-(p * np.log(p + 1e-9)).sum())
    organ = classes[top]

    # 3. Abstain Logic
    if conf < CONF_MIN or ent > ENTROPY_MAX:
        verdict = "UNCERTAIN"
        route = None
        is_liver = False
    else:
        verdict = organ
        route = ROUTE.get(organ)
        is_liver = organ == "liver"

    top3 = sorted(
        [(classes[i], round(float(p[i]), 3)) for i in p.argsort()[-3:][::-1]],
        key=lambda x: -x[1],
    )

    return {
        "path": name,
        "verdict": verdict,
        "is_liver_us": is_liver,
        "organ": organ,
        "confidence": round(conf, 4),
        "entropy": round(ent, 3),
        "route": route,
        "quality": q["decision"],
        "q_score": q.get("quality"),
        "reasons": q.get("reasons"),
        "top3": top3,
    }
