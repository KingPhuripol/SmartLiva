import json

import numpy as np
import pytest

from src.config import FAT_WEIGHTS_PATH
from src.workflow.specialists import fatty_liver as fl


def test_preprocess_drops_the_border_and_keeps_the_scale():
    img = np.zeros((500, 700), np.uint8)
    img[int(0.12 * 500) : int(0.95 * 500), int(0.08 * 700) : int(0.92 * 700)] = 200
    x = fl.preprocess(img)
    assert x.shape == (1, 1, 256, 256) and x.min() == x.max() == 200


def test_missing_model_is_an_error(monkeypatch, tmp_path):
    monkeypatch.setattr(fl, "FAT_WEIGHTS_PATH", tmp_path / "none.onnx")
    assert "error" in fl.evaluate_steatosis(np.zeros((500, 700), np.uint8))


@pytest.mark.skipif(not FAT_WEIGHTS_PATH.exists(), reason="weights not installed")
def test_answer_follows_the_cut_off():
    r = fl.evaluate_steatosis(np.random.default_rng(0).integers(0, 255, (500, 700), np.uint8))
    assert r["value"] == ("Positive" if r["score"] >= 0 else "Negative")
    assert json.loads(FAT_WEIGHTS_PATH.with_suffix(".json").read_text())["status"] == "experimental"
