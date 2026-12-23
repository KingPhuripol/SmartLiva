import json

import numpy as np
import pytest
from PIL import Image

from src.config import LESION_CLASSES, LESION_WEIGHTS_PATH
from src.workflow.specialists import lesion

IMG = Image.new("RGB", (700, 500))
LIVER = np.zeros((500, 700), np.uint8)
LIVER[:, :350] = 1  # the left half


@pytest.fixture
def fake(monkeypatch, tmp_path):
    """Four raw detections as RF-DETR gives them: centre, size, and 8 logits of which the last is unused."""
    dets = np.array([[[0.2, 0.5, 0.1, 0.2], [0.2, 0.5, 0.1, 0.21], [0.8, 0.5, 0.1, 0.2], [0.5, 0.5, 0.1, 0.1]]], np.float32)
    logits = np.full((1, 4, 8), -9.0, np.float32)
    logits[0, 0, 2], logits[0, 1, 6], logits[0, 2, 3], logits[0, 3, 0] = 2, 1, 1, -3
    logits[0, :, 7] = 9

    class Session:
        def run(self, _, feed):
            assert feed["input"].shape == (1, 3, 512, 512) and feed["input"].dtype == np.float32
            return [dets, logits]

    path = tmp_path / "m.onnx"
    path.touch()
    monkeypatch.setattr(lesion, "LESION_WEIGHTS_PATH", path)
    monkeypatch.setattr(lesion, "session", lambda _: Session())
    monkeypatch.setattr(lesion, "_cutoff", lambda: 0.3)


def test_cut_off_overlap_and_boxes(fake):
    r = lesion.evaluate_lesions(IMG, LIVER)
    assert [f["label"] for f in r["findings"]] == ["HCC", "Cyst"]  # the CCA box on the same spot scored lower
    assert np.allclose(r["regions"][0]["points"], [[0.15, 0.4], [0.25, 0.6]])
    assert r["confidence"] == r["findings"][0]["confidence"]


def test_a_box_outside_the_liver_is_shown_and_named(fake):
    assert "1 ตำแหน่งอยู่นอกขอบเขตตับ" in lesion.evaluate_lesions(IMG, LIVER)["rationale"]


def test_nothing_found_is_not_called_normal(fake, monkeypatch):
    monkeypatch.setattr(lesion, "_cutoff", lambda: 0.99)
    r = lesion.evaluate_lesions(IMG, LIVER)
    assert r["findings"] == [] and r["confidence"] is None and "ไม่ได้แปลว่าไม่มีรอยโรค" in r["rationale"]


def test_missing_model_is_an_error(monkeypatch, tmp_path):
    monkeypatch.setattr(lesion, "LESION_WEIGHTS_PATH", tmp_path / "none.onnx")
    assert "error" in lesion.evaluate_lesions(IMG, LIVER)


@pytest.mark.skipif(not LESION_WEIGHTS_PATH.exists(), reason="weights not installed")
def test_installed_model_matches_its_card():
    card = json.loads(LESION_WEIGHTS_PATH.with_suffix(".json").read_text(encoding="utf-8"))
    assert card["classes"] == list(LESION_CLASSES.values()) and 0 < card["cutoff"] < 1
    boxes, classes, scores = lesion.predict(IMG)
    assert len(boxes) == len(classes) == len(scores) == 300 and classes.max() < 7
