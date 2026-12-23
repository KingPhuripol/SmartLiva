"""The whole path, with the installed models: upload, gate, outline, readers, report."""

import io

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid

from src.api.server import app
from src.config import BASE_DIR, MODELS

client = TestClient(app)
SCAN = BASE_DIR / "frontend/public/scans/drawn-lesion.jpg"


def png(pixels: np.ndarray) -> bytes:
    out = io.BytesIO()
    Image.fromarray(pixels).save(out, "PNG")
    return out.getvalue()


def test_an_unreadable_file_is_refused():
    r = client.post("/analyze", files={"image": ("x.jpg", b"not an image")})
    assert r.status_code == 400 and r.json()["error"]["code"] == "BAD_IMAGE"


@pytest.mark.skipif(not MODELS["organ_gate"].exists(), reason="weights not installed")
@pytest.mark.parametrize("agent", ["fibrosis", "lesion", "steatosis", "fluke"])
def test_a_picture_that_is_not_an_ultrasound_never_reaches_a_reader(agent):
    noise = np.random.default_rng(0).integers(0, 255, (400, 500, 3), np.uint8)
    r = client.post(f"/api/v1/agents/{agent}", files={"file": ("x.png", png(noise))})
    assert r.status_code == 422


def test_report_draft():
    r = client.post("/api/v1/report/draft", json={"fibrosis_risk": "ต่ำ", "lesions": []})
    assert r.status_code == 200 and "ความเสี่ยงต่ำ" in r.json()["text"]


def test_other_local_apps_cannot_read_saved_reviews():
    def allowed(origin):
        return client.get("/health", headers={"Origin": origin}).headers.get("access-control-allow-origin")

    assert allowed("http://localhost:5173") and not allowed("http://localhost:3000")


def test_files_outside_the_web_folder_are_not_served():
    r = client.get("/..%2fapp.py")
    assert "uvicorn" not in r.text


def dicom(pixels: np.ndarray) -> bytes:
    meta = FileMetaDataset()
    meta.TransferSyntaxUID, meta.MediaStorageSOPInstanceUID = ExplicitVRLittleEndian, generate_uid()
    meta.MediaStorageSOPClassUID = "1.2.840.10008.5.1.4.1.1.6.1"  # ultrasound image
    ds = FileDataset(None, {}, file_meta=meta, preamble=b"\0" * 128)
    ds.SOPClassUID, ds.SOPInstanceUID, ds.Modality = meta.MediaStorageSOPClassUID, meta.MediaStorageSOPInstanceUID, "US"
    ds.PatientName, ds.PatientID = "Somchai^Test", "HN123"
    ds.Rows, ds.Columns = pixels.shape[:2]
    ds.SamplesPerPixel, ds.PhotometricInterpretation, ds.PlanarConfiguration = 3, "RGB", 0
    ds.BitsAllocated = ds.BitsStored = 8
    ds.HighBit, ds.PixelRepresentation, ds.PixelData = 7, 0, pixels.tobytes()
    out = io.BytesIO()
    ds.save_as(out, enforce_file_format=True)
    return out.getvalue()


def test_dicom_is_read_and_its_patient_name_stays_out_of_the_reply():
    scan = np.array(Image.open(SCAN).convert("RGB"))
    r = client.post("/api/v1/dicom/anonymize", files={"file": ("x.dcm", dicom(scan))})
    assert r.status_code == 200 and "Somchai" not in r.text and "HN123" not in r.text
    if MODELS["organ_gate"].exists():
        a = client.post("/analyze", files={"image": ("x.dcm", dicom(scan))}).json()
        assert a["is_liver_us"] and (a["image"]["width"], a["image"]["height"]) == scan.shape[1::-1]


@pytest.mark.skipif(not all(p.exists() for p in MODELS.values()), reason="weights not installed")
@pytest.mark.parametrize("agent", ["fibrosis", "lesion", "steatosis"])
def test_every_reader_answers_on_a_liver_scan(agent):
    r = client.post(f"/api/v1/agents/{agent}", files={"file": ("x.jpg", SCAN.read_bytes())})
    assert r.status_code == 200 and r.json()["rationale"] and r.json()["value"] is not None


def test_another_website_cannot_save_a_review():
    assert client.post("/api/feedback", content="{}", headers={"content-type": "text/plain"}).status_code == 415
