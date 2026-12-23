"""Paths and class names."""

import os
from pathlib import Path
from typing import Dict

BASE_DIR: Path = Path(__file__).resolve().parents[2]

WEIGHTS_DIR: Path = Path(os.getenv("SMARTLIVA_WEIGHTS", BASE_DIR / "weights" / "app"))
ORGAN_GATE_PATH: Path = WEIGHTS_DIR / "organ_gate.onnx"
LIVER_OUTLINE_PATH: Path = WEIGHTS_DIR / "liver_outline.onnx"
FIBROSIS_PATH: Path = WEIGHTS_DIR / "fibrosis.onnx"
FAT_WEIGHTS_PATH: Path = WEIGHTS_DIR / "fat_dinov3s.onnx"
LESION_WEIGHTS_PATH: Path = WEIGHTS_DIR / "lesion_rfdetr_s.onnx"
MODELS: Dict[str, Path] = {
    "organ_gate": ORGAN_GATE_PATH,
    "liver_outline": LIVER_OUTLINE_PATH,
    "fibrosis": FIBROSIS_PATH,
    "fat": FAT_WEIGHTS_PATH,
    "lesion": LESION_WEIGHTS_PATH,
}

FLYWHEEL_DIR: Path = BASE_DIR / "data" / "flywheel"
FLYWHEEL_DB_PATH: Path = FLYWHEEL_DIR / "flywheel.db"
STATIC_DIR: Path = BASE_DIR / "public"  # built by `npm run build`

# The order the lesion labels were drawn in. Names inside the old YOLO weights are wrong.
LESION_CLASSES: Dict[int, str] = {
    0: "FFC",  # focal fatty change
    1: "FFS",  # focal fatty sparing
    2: "HCC",
    3: "Cyst",
    4: "Hemangioma",
    5: "Dysplastic",
    6: "CCA",
}
