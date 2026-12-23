"""One ONNX Runtime session per model file, on the CPU, shared by all requests."""

from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime as ort

MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


@lru_cache(maxsize=None)
def session(path: Path) -> ort.InferenceSession:
    return ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])


def normalize(rgb: np.ndarray) -> np.ndarray:
    """Height x width x 3 in 0..255 to a batch of one, with ImageNet scaling."""
    return ((rgb.astype(np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1)[None]
