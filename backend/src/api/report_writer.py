"""Report draft in fixed sentences from the readers' findings. No language model is involved."""

from typing import List, Literal, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/report", tags=["Report draft"])

LESIONS = {
    "FFC": "ไขมันสะสมเฉพาะที่ (FFC)",
    "FFS": "บริเวณเว้นไขมัน (FFS)",
    "HCC": "สงสัย HCC",
    "CCA": "สงสัย CCA",
    "Cyst": "ถุงน้ำ (Cyst)",
    "Hemangioma": "Hemangioma",
    "Dysplastic": "Dysplastic nodule",
}


class Findings(BaseModel):
    """``fibrosis`` is set only when the physician gave a stage. The model itself reports a risk group.

    ``steatosis`` with "น่าจะ" comes from the model. Without it, the physician said so.
    """

    fibrosis_risk: Optional[Literal["ต่ำ", "ปานกลาง", "สูง"]] = None
    fibrosis: Optional[Literal["F0", "F1", "F2", "F3", "F4"]] = None
    steatosis: Optional[Literal["น่าจะมีไขมัน", "ไม่น่าจะมีไขมัน", "มีไขมัน", "ไม่มีไขมัน"]] = None
    lesions: Optional[List[str]] = Field(default=None, max_length=50)
    fluke: Optional[Literal["Positive", "Negative"]] = None


class Draft(BaseModel):
    text: str


def template(f: Findings) -> str:
    """Findings in fixed sentences. A missing finding is stated, never assumed normal."""
    lines = [
        f"พังผืด: ระดับ {f.fibrosis} ตามที่แพทย์ระบุ"
        if f.fibrosis
        else f"พังผืด: ความเสี่ยง{f.fibrosis_risk} จากการประเมินด้วยภาพ"
        if f.fibrosis_risk
        else "พังผืด: ไม่ได้ประเมิน",
        "ไขมันในตับ: ไม่ได้ประเมิน"
        if not f.steatosis
        else f"ไขมันในตับ: {f.steatosis} จากการประเมินด้วยภาพ (งานทดลอง)"
        if "น่าจะ" in f.steatosis
        else f"ไขมันในตับ: {f.steatosis} ตามที่แพทย์ระบุ",
    ]
    if f.lesions is None:
        lines.append("รอยโรคเฉพาะที่: ไม่ได้ประเมิน")
    elif f.lesions:
        lines.append(
            f"รอยโรคเฉพาะที่: ระบบระบุ {len(f.lesions)} ตำแหน่ง ได้แก่ "
            + ", ".join(LESIONS.get(x, x) for x in f.lesions)
        )
    else:
        lines.append("รอยโรคเฉพาะที่: ระบบไม่พบตำแหน่งที่ผ่านเกณฑ์")
    lines.append(
        {"Positive": "พยาธิใบไม้ตับ: มีปัจจัยเสี่ยงจากประวัติ", "Negative": "พยาธิใบไม้ตับ: ไม่พบปัจจัยเสี่ยงจากประวัติ"}.get(
            f.fluke or "", "พยาธิใบไม้ตับ: ไม่ได้ประเมิน"
        )
    )
    if {"HCC", "CCA", "ก้อนร้าย"} & set(f.lesions or []):
        lines.append("ข้อเสนอ: พิจารณา CT หรือ MRI แบบฉีดสารทึบรังสีเพื่อยืนยันชนิดของรอยโรค")
    elif f.fibrosis in ("F3", "F4") or (not f.fibrosis and f.fibrosis_risk == "สูง"):
        lines.append("ข้อเสนอ: พิจารณายืนยันด้วย elastography")
    return "\n".join(lines)


@router.post("/draft", response_model=Draft)
def draft_report(f: Findings) -> Draft:
    return Draft(text=template(f))
