"""ด่านคุณภาพภาพ: คม คอนทราสต์ พื้นที่สัญญาณ และความอิ่มตัว

REJECT คือคุณภาพต่ำจนไม่ควรวิเคราะห์ BORDERLINE คือก้ำกึ่ง ACCEPT คือดีพอ
เกณฑ์เป็นค่าตั้งต้น ยังไม่ได้ปรับตามเครื่องอัลตราซาวด์
"""

import numpy as np
from PIL import Image

# ---- ค่าตั้งต้น (ปรับได้ผ่าน calibrate) ----
TH = {
    "content_min": 0.12,     # สัดส่วนพื้นที่มีสัญญาณขั้นต่ำ
    "sharp_min": 6.0,        # variance ของ Laplacian ขั้นต่ำ (เบลอมาก = ต่ำ)
    "sharp_border": 12.0,
    "contrast_min": 0.045,   # std ภายในพื้นที่สัญญาณ (0-1)
    "contrast_border": 0.075,
    "white_max": 0.35,       # จุดขาวล้น (overlay/เกน) มากไป
}


def _gray(path_or_img):
    if isinstance(path_or_img, str):
        img = Image.open(path_or_img)
    elif isinstance(path_or_img, np.ndarray):
        img = Image.fromarray(path_or_img)
    else:
        img = path_or_img
    g = np.asarray(img.convert("L"), np.float32)
    return g


def _laplacian_var(g):
    """ความคม: variance ของ discrete Laplacian (ไม่พึ่ง scipy)"""
    lap = (-4 * g
           + np.roll(g, 1, 0) + np.roll(g, -1, 0)
           + np.roll(g, 1, 1) + np.roll(g, -1, 1))
    return float(lap[1:-1, 1:-1].var())


def measure(path_or_img):
    """no-reference metrics ของภาพ US"""
    g = _gray(path_or_img)
    signal = g > 15                     # พื้นที่มีสัญญาณ (ไม่ใช่พื้นดำ)
    content = float(signal.mean())
    vals = g[signal] / 255.0 if signal.any() else np.array([0.0])
    contrast = float(vals.std())
    white = float((g[signal] > 245).mean()) if signal.any() else 0.0
    black = float((g < 8).mean())
    sharp = _laplacian_var(g)
    return {"content_frac": round(content, 4), "sharpness": round(sharp, 2),
            "contrast": round(contrast, 4), "white_frac": round(white, 4),
            "black_frac": round(black, 4)}


def assess(path):
    """คืน dict: {decision, quality, metrics, reasons}"""
    m = measure(path)
    reasons = []

    if m["content_frac"] < TH["content_min"]:
        reasons.append(f"content<{TH['content_min']}")
    if m["sharpness"] < TH["sharp_min"]:
        reasons.append(f"blurry(sharp<{TH['sharp_min']})")
    if m["contrast"] < TH["contrast_min"]:
        reasons.append(f"lowcontrast(<{TH['contrast_min']})")
    if m["white_frac"] > TH["white_max"]:
        reasons.append(f"saturated(white>{TH['white_max']})")
    if reasons:
        return {"decision": "REJECT", "quality": 0.2, "metrics": m, "reasons": reasons}

    # borderline band
    border = []
    if m["sharpness"] < TH["sharp_border"]:
        border.append("soft")
    if m["contrast"] < TH["contrast_border"]:
        border.append("mild_contrast")

    # quality score (0-1) หยาบ ๆ จาก sharpness+contrast+content
    q = float(np.clip(
        0.45 * np.clip(m["sharpness"] / 30.0, 0, 1) +
        0.35 * np.clip(m["contrast"] / 0.15, 0, 1) +
        0.20 * np.clip(m["content_frac"] / 0.5, 0, 1), 0, 1))

    dec = "BORDERLINE" if border else "ACCEPT"
    return {"decision": dec, "quality": round(q, 3), "metrics": m, "reasons": border}
