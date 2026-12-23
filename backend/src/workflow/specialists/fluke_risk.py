"""Liver fluke risk from history and labs.

This is a point score, not an image model: no trained detector for
Opisthorchis viverrini exists here, so it draws nothing on the image and
reports no confidence.
"""

from typing import Any, Dict, Optional

HISTORY = (
    ("raw_fish_consumption", 0.55, "กินปลาน้ำจืดดิบ"),
    ("fluke_infection_history", 0.30, "เคยติดพยาธิใบไม้ตับ"),
    ("family_cancer_history", 0.15, "ครอบครัวมีมะเร็งท่อน้ำดี"),
    ("endemic_area", 0.10, "อยู่ในพื้นที่ระบาด"),
)
LABS = (("alp", 120, 0.15, "ALP สูงกว่า 120 U/L"), ("ca19_9", 37, 0.20, "CA 19-9 สูงกว่า 37 U/mL"))


def evaluate_fluke_findings(
    history: Optional[Dict[str, Any]] = None, lab: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    if not history:
        return {"error": "ยังไม่มีประวัติผู้ป่วย จึงประเมินความเสี่ยงพยาธิไม่ได้"}
    lab = lab or {}
    hits = [(w, text) for key, w, text in HISTORY if history.get(key)]
    hits += [(w, text) for key, limit, w, text in LABS if (lab.get(key) or 0) > limit]
    score = round(min(1.0, sum(w for w, _ in hits)), 2)
    verdict = "Positive" if score >= 0.25 else "Negative"
    return {
        "verdict": verdict,
        "confidence": None,
        "risk_score": score,
        "regions": [],
        "rationale": (
            "ปัจจัยเสี่ยงที่พบ: " + ", ".join(text for _, text in hits) + " ยืนยันด้วยการตรวจไข่พยาธิในอุจจาระ"
            if hits
            else "ไม่พบปัจจัยเสี่ยงจากประวัติที่กรอก"
        ),
    }
