"""FastAPI server for SmartLiva. Every model runs on this machine through ONNX Runtime.

- POST /analyze                  : image quality, organ gate and liver outline
- POST /api/v1/agents/fibrosis   : fibrosis risk group
- POST /api/v1/agents/lesion     : focal lesions, 7 classes
- POST /api/v1/agents/steatosis  : fat / no fat (experimental)
- POST /api/v1/agents/fluke      : liver fluke risk score from history, not from the image
- POST /api/v1/report/draft      : report text from a fixed template
- POST /api/v1/dicom/anonymize   : DICOM without patient tags
- POST /api/feedback             : save a physician's review
- GET  /api/feedback/history     : saved reviews
- GET  /health                   : which models are installed
"""

import base64
import io
import json
import logging
import sys
import time
import traceback
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional, Tuple

import cv2
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from PIL import Image

from src.api.report_writer import router as report_writer_router
from src.config import MODELS, STATIC_DIR
from src.database.flywheel import get_feedback_history, init_db, save_feedback
from src.dicom import anonymize_dicom_dataset, is_dicom_file, mask_burned_in_annotations, parse_dicom
from src.dicom.encode import black_out_header, cv2_to_base64
from src.models.gate.classify import classify
from src.models.segmentation.seg_contour import contour_of, draw as draw_contour_overlay, predict_mask
from src.onnx_model import session
from src.workflow.gatekeeper import run_organ_gatekeeper_harness
from src.workflow.specialists.fatty_liver import evaluate_steatosis
from src.workflow.specialists.fibrosis import evaluate_fibrosis
from src.workflow.specialists.fluke_risk import evaluate_fluke_findings
from src.workflow.specialists.lesion import evaluate_lesions

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("SmartLiva.Server")

API_VERSION = "1.1"
MODEL_VERSION = "2.0.0"
MAX_UPLOAD_BYTES = 25 * 1024 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    for name, path in MODELS.items():
        if path.exists():
            session(path)
        else:
            logger.warning("Model %s is missing: %s. Run scripts/get_models.sh", name, path)
    yield


app = FastAPI(
    title="SmartLiva",
    description="Reading support for liver ultrasound. Research prototype, not a medical device.",
    version=MODEL_VERSION,
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    # Saved reviews hold patient images, so only the Vite dev server may read them from another port.
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(report_writer_router)


@app.exception_handler(HTTPException)
async def http_error(_: Request, err: HTTPException) -> JSONResponse:
    """``detail`` is for people, ``error.code`` is what the screen acts on."""
    code = {400: "BAD_IMAGE", 413: "TOO_LARGE"}.get(err.status_code, "INFERENCE_FAILED" if err.status_code >= 500 else "REJECTED")
    return JSONResponse(status_code=err.status_code, content={"detail": err.detail, "error": {"code": code}})


async def _read_upload(file: UploadFile) -> Tuple[Image.Image, np.ndarray]:
    """The image as stored, and a copy with the header strip blacked out."""
    contents = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large. Maximum size is 25MB.")
    if not contents:
        raise HTTPException(status_code=400, detail="Empty upload file.")
    if (file.filename or "").lower().endswith((".dcm", ".dicom")) or is_dicom_file(contents):
        try:
            bgr, _ = mask_burned_in_annotations(parse_dicom(contents)[0])
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            return Image.fromarray(rgb), rgb
        except Exception as err:
            logger.warning("Not readable as DICOM, trying as an ordinary image: %s", err)
    try:
        img = Image.open(io.BytesIO(contents)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400, detail="เปิดไฟล์ภาพนี้ไม่ได้")
    return img, black_out_header(np.array(img))


async def _read_liver_image(file: UploadFile) -> Tuple[Image.Image, np.ndarray]:
    """Upload for a disease reader: anything that is not a liver ultrasound stops here."""
    img, masked = await _read_upload(file)
    gate = run_organ_gatekeeper_harness(masked)
    if not gate.is_liver:
        raise HTTPException(status_code=422, detail=f"ภาพที่อัปโหลดไม่ใช่อัลตราซาวด์ตับ ({gate.rejection_reason})")
    return img, masked


def _reader_unavailable(result: Dict[str, Any]) -> None:
    """A reader that could not run must not look like a normal finding."""
    if result.get("error"):
        raise HTTPException(status_code=503, detail=result["error"])


def _reply(agent: str, version: str, t0: float, result: Dict[str, Any], **fields: Any) -> JSONResponse:
    _reader_unavailable(result)
    return JSONResponse(content={
        "agentId": agent,
        "confidence": result.get("confidence"),
        "regions": result.get("regions", []),
        "rationale": result["rationale"],
        "modelVersion": f"{version}-{MODEL_VERSION}",
        "inferenceMs": round((time.perf_counter() - t0) * 1000),
        "simulated": False,
        **{k: v(result) for k, v in fields.items()},
    })


def _liver_mask(img: Image.Image) -> np.ndarray:
    return (predict_mask(img) == 1).astype(np.uint8)


@app.get("/health")
@app.get("/api/health")
def health_check() -> Dict[str, Any]:
    models = {name: path.exists() for name, path in MODELS.items()}
    return {
        "ok": all(models.values()),
        "status": "healthy" if all(models.values()) else "models_missing",
        "service": "SmartLiva",
        "version": MODEL_VERSION,
        "api_version": API_VERSION,
        "models": models,
    }


@app.post("/analyze")
async def analyze_supervisor_protocol(
    image: UploadFile = File(...),
    site_id: Optional[str] = Form(""),
    overlay: Optional[str] = Form("false"),
    force_contour: Optional[str] = Form("false"),
    gate_only: Optional[str] = Form("false"),
) -> JSONResponse:
    """Analyze image conforming to the Supervisor API 1.1 contract."""
    t0 = time.perf_counter()
    pil_img, _ = await _read_upload(image)
    width, height = pil_img.size

    # 1. Organ Gatekeeper & Quality
    t_gate_0 = time.perf_counter()
    gate_res = classify(pil_img, filename=image.filename)
    gate_ms = (time.perf_counter() - t_gate_0) * 1000.0

    is_liver = bool(gate_res.get("is_liver_us"))
    want_force = str(force_contour).lower() in ("true", "1", "yes")
    want_gate_only = str(gate_only).lower() in ("true", "1", "yes")
    want_overlay = str(overlay).lower() in ("true", "1", "yes")

    # 2. Contour Segmentation
    contour_res: Dict[str, Any] = {}
    contour_ms = 0.0
    overlay_b64: Optional[str] = None

    if not want_gate_only and (is_liver or want_force):
        t_c_0 = time.perf_counter()
        raw_contours = contour_of(pil_img, classes=(1,))  # Liver only for API 1.1
        contour_ms = (time.perf_counter() - t_c_0) * 1000.0

        liver_polys = raw_contours.get("liver", [])
        if liver_polys:
            polys_json = []
            for p in liver_polys:
                polys_json.append({
                    "outer": [[round(float(x), 1), round(float(y), 1)] for x, y in p["outer"]],
                    "holes": [[[round(float(x), 1), round(float(y), 1)] for x, y in h] for h in p["holes"]],
                    "n_points": len(p["outer"]),
                    "area_px": round(p["area_px"], 1),
                    "area_pct_frame": round(100.0 * p["area_px"] / max(1, width * height), 2),
                    "perimeter_px": round(p["perimeter_px"], 1),
                })
            area_total = sum(p["area_px"] for p in liver_polys)
            pct_total = 100.0 * area_total / max(1, width * height)
            contour_res["liver"] = {
                "found": True,
                "polygons": polys_json,
                "area_px_total": round(area_total, 1),
                "area_pct_frame_total": round(pct_total, 2),
            }
        else:
            contour_res["liver"] = {
                "found": False,
                "polygons": [],
                "area_px_total": 0,
                "area_pct_frame_total": 0,
            }

        if want_overlay and liver_polys:
            drawn_arr = draw_contour_overlay(pil_img, raw_contours)
            _, buf = cv2.imencode(".png", cv2.cvtColor(drawn_arr, cv2.COLOR_RGB2BGR))
            overlay_b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    else:
        contour_res["liver"] = {
            "found": False,
            "polygons": [],
            "area_px_total": 0,
            "area_pct_frame_total": 0,
        }

    # 3. Warnings
    warnings = []
    if not (site_id or "").strip():
        warnings.append("SCANNER_NOT_CALIBRATED")
    if gate_res.get("confidence") and float(gate_res["confidence"]) < 0.55:
        warnings.append("LOW_CONFIDENCE")
    if want_force:
        warnings.append("FORCED_CONTOUR")

    total_ms = (time.perf_counter() - t0) * 1000.0

    return JSONResponse(content={
        "ok": True,
        "api_version": API_VERSION,
        "model_version": MODEL_VERSION,
        "image": {"name": image.filename or "image.jpg", "width": width, "height": height},
        "verdict": gate_res.get("verdict"),
        "is_liver_us": is_liver,
        "confidence": gate_res.get("confidence"),
        "quality": {
            "status": gate_res.get("quality"),
            "score": gate_res.get("q_score"),
            "reasons": gate_res.get("reasons"),
        },
        "top3": gate_res.get("top3", []),
        "regions": contour_res,
        "overlay_png_base64": overlay_b64,
        "warnings": warnings,
        "timing_ms": {
            "gate": int(round(gate_ms)),
            "contour": int(round(contour_ms)),
            "total": int(round(total_ms)),
        },
    })


@app.post("/api/v1/agents/fibrosis")
async def agent_fibrosis(file: UploadFile = File(...), view: Optional[str] = Form(None)) -> JSONResponse:
    t0 = time.perf_counter()
    img, masked = await _read_liver_image(file)
    result = evaluate_fibrosis(cv2.cvtColor(masked, cv2.COLOR_RGB2GRAY), _liver_mask(img), view)
    return _reply(
        "fibrosis", "fibrosis-ensemble", t0, result,
        value=lambda r: r["stage"], headline=lambda r: f"เสี่ยง{r['risk_tier']}",
    )


@app.post("/api/v1/agents/lesion")
async def agent_lesion(file: UploadFile = File(...)) -> JSONResponse:
    t0 = time.perf_counter()
    img, _ = await _read_liver_image(file)
    return _reply("lesion", "rfdetr-lesion", t0, evaluate_lesions(img, _liver_mask(img)), value=lambda r: {"findings": r["findings"]})


@app.post("/api/v1/agents/steatosis")
async def agent_steatosis(file: UploadFile = File(...)) -> JSONResponse:
    t0 = time.perf_counter()
    _, masked = await _read_liver_image(file)
    result = evaluate_steatosis(cv2.cvtColor(masked, cv2.COLOR_RGB2GRAY))
    # The score is not a calibrated probability, so no confidence is sent.
    return _reply(
        "steatosis", "fat-dinov3s", t0, result,
        value=lambda r: r["value"], headline=lambda r: r["headline"], confidence=lambda r: None,
    )


def _form_json(text: Optional[str]) -> Optional[Dict[str, Any]]:
    try:
        return json.loads(text) if text else None
    except ValueError:
        raise HTTPException(status_code=400, detail="ข้อมูลประวัติหรือผลเลือดอ่านไม่ได้")


@app.post("/api/v1/agents/fluke")
async def agent_fluke(
    file: UploadFile = File(...), history_json: Optional[str] = Form(None), lab_json: Optional[str] = Form(None)
) -> JSONResponse:
    t0 = time.perf_counter()
    await _read_liver_image(file)
    result = evaluate_fluke_findings(_form_json(history_json), _form_json(lab_json))
    return _reply("fluke", "fluke-risk", t0, result, value=lambda r: r["verdict"], risk_score=lambda r: r["risk_score"])


@app.post("/api/feedback")
async def submit_feedback(request: Request) -> JSONResponse:
    """Save a physician's review on this machine."""
    # Other websites can post plain text here without asking; JSON makes the browser ask first, and CORS says no.
    if not request.headers.get("content-type", "").startswith("application/json"):
        raise HTTPException(status_code=415, detail="Send JSON.")
    try:
        body = await request.json()
        result = save_feedback(body)
        return JSONResponse(content={"success": True, "message": "Feedback saved successfully", "result": result})
    except Exception as err:
        logger.error(f"Error saving feedback: {err}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail="Failed to save feedback data.")


@app.get("/api/feedback/history")
def get_feedback_records(limit: int = 50) -> JSONResponse:
    """Retrieve recent audited clinician feedback records."""
    records = get_feedback_history(limit=limit)
    return JSONResponse(content={"count": len(records), "records": records})


@app.post("/api/v1/dicom/anonymize")
async def anonymize_dicom_api(file: UploadFile = File(...)) -> JSONResponse:
    """Anonymize uploaded DICOM ultrasound file according to PDPA & HIPAA requirements."""
    contents = await file.read(MAX_UPLOAD_BYTES + 1)
    if not contents or len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413 if contents else 400, detail="Empty file, or larger than 25MB.")
    try:

        # Parse DICOM
        bgr_img, dcm_meta = parse_dicom(contents)
        sanitized_bgr, audit_info = mask_burned_in_annotations(bgr_img)
        preview_b64 = cv2_to_base64(sanitized_bgr)

        # Anonymize tags in dataset
        import pydicom
        ds = pydicom.dcmread(io.BytesIO(contents), force=True)
        _, anon_report = anonymize_dicom_dataset(ds)

        return JSONResponse(content={
            "status": "success",
            "study_id": anon_report.pseudo_study_id,
            "tags_cleared_count": anon_report.tags_cleared_count,
            "burned_in_mask": audit_info,
            "preview_b64": preview_b64,
            "scale_calibrated": dcm_meta.physical_scale.calibrated,
            "pixel_spacing_x_mm": dcm_meta.physical_scale.pixel_spacing_x_mm,
            "pixel_spacing_y_mm": dcm_meta.physical_scale.pixel_spacing_y_mm,
        })
    except Exception as e:
        # The reason may quote patient tags, so only its type is logged and none of it is sent.
        logger.error("DICOM could not be anonymized: %s", type(e).__name__)
        raise HTTPException(status_code=500, detail="Failed to anonymize DICOM.")


@app.get("/{path:path}")
def web_app(path: str) -> FileResponse:
    """The built screens. ``no-cache`` makes the browser ask for a newer page after an update."""
    target = (STATIC_DIR / path).resolve()
    if path and target.is_file() and target.is_relative_to(STATIC_DIR):
        return FileResponse(target)
    index = STATIC_DIR / "index.html"
    if not index.exists():
        raise HTTPException(status_code=404, detail="Run 'npm run build' in frontend/ first")
    return FileResponse(index, headers={"Cache-Control": "no-cache"})
