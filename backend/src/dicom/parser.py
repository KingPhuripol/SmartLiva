"""SmartLiva DICOM Ingestion & Parsing Engine.

Handles medical ultrasound DICOM (.dcm) files:
- Single-frame 2D B-mode images
- Multi-frame Cine loops (with representative frame selection)
- Color space conversion (MONOCHROME1, MONOCHROME2, RGB, YBR)
- Physical scale calibration (Pixel Spacing & Ultrasound Region Sequences)
"""

import io
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np
import pydicom
from pydicom.dataset import FileDataset
from pydicom.pixel_data_handlers.util import apply_voi_lut

logger = logging.getLogger("smartliva.dicom.parser")


@dataclass
class DicomPhysicalScale:
    """Physical ultrasound pixel calibration."""
    pixel_spacing_x_mm: Optional[float] = None
    pixel_spacing_y_mm: Optional[float] = None
    calibrated: bool = False
    calibration_method: str = "none"

    def estimate_size_mm(self, width_px: float, height_px: float) -> Tuple[Optional[float], Optional[float]]:
        """Calculate physical dimensions in mm given pixel dimensions."""
        if not self.calibrated or self.pixel_spacing_x_mm is None or self.pixel_spacing_y_mm is None:
            return None, None
        width_mm = width_px * self.pixel_spacing_x_mm
        height_mm = height_px * self.pixel_spacing_y_mm
        return round(width_mm, 2), round(height_mm, 2)


@dataclass
class DicomMetadata:
    """Medical metadata parsed from DICOM headers."""
    study_instance_uid: str = ""
    series_instance_uid: str = ""
    sop_instance_uid: str = ""
    modality: str = "US"
    manufacturer: str = "Unknown"
    manufacturer_model: str = "Unknown"
    transducer_frequency_mhz: Optional[float] = None
    transducer_type: str = "Convex"
    num_frames: int = 1
    image_width: int = 0
    image_height: int = 0
    photometric_interpretation: str = "MONOCHROME2"
    physical_scale: DicomPhysicalScale = field(default_factory=DicomPhysicalScale)
    raw_tags: Dict[str, Any] = field(default_factory=dict)


class DicomParseError(Exception):
    """Raised when a DICOM file cannot be read or decoded."""
    pass


def is_dicom_file(source: Union[str, Path, bytes, io.BytesIO]) -> bool:
    """Check if the provided input is a valid DICOM file (by 128-byte preamble + DICM magic)."""
    try:
        if isinstance(source, (str, Path)):
            with open(source, "rb") as f:
                preamble = f.read(132)
        elif isinstance(source, bytes):
            preamble = source[:132]
        elif isinstance(source, io.BytesIO):
            pos = source.tell()
            preamble = source.read(132)
            source.seek(pos)
        else:
            return False

        if len(preamble) >= 132 and preamble[128:132] == b"DICM":
            return True
        # Attempt minimal pydicom probe without header preamble
        if isinstance(source, (str, Path)):
            pydicom.dcmread(str(source), stop_before_pixels=True, force=False)
            return True
        elif isinstance(source, (bytes, io.BytesIO)):
            buf = io.BytesIO(source) if isinstance(source, bytes) else source
            pydicom.dcmread(buf, stop_before_pixels=True, force=False)
            return True
    except Exception:
        return False
    return False


def _extract_physical_scale(ds: FileDataset) -> DicomPhysicalScale:
    """Extract physical spacing (mm/pixel) from PixelSpacing or Ultrasound Regions Sequence."""
    scale = DicomPhysicalScale()

    # 1. Check standard Pixel Spacing (0028, 0030)
    if "PixelSpacing" in ds and ds.PixelSpacing:
        try:
            spacing = [float(v) for v in ds.PixelSpacing]
            if len(spacing) >= 2 and spacing[0] > 0 and spacing[1] > 0:
                scale.pixel_spacing_y_mm = spacing[0]
                scale.pixel_spacing_x_mm = spacing[1]
                scale.calibrated = True
                scale.calibration_method = "PixelSpacing (0028,0030)"
                return scale
        except Exception as e:
            logger.warning(f"Error parsing PixelSpacing: {e}")

    # 2. Check Sequence of Ultrasound Regions (0018, 6011)
    if "SequenceOfUltrasoundRegions" in ds:
        try:
            for region in ds.SequenceOfUltrasoundRegions:
                # Region Spatial Format: 1 = 2D (tissue)
                # Physical Units X/Y: 3 = cm
                delta_x = getattr(region, "PhysicalDeltaX", None)
                delta_y = getattr(region, "PhysicalDeltaY", None)
                unit_x = getattr(region, "PhysicalUnitsXDirection", 3)
                unit_y = getattr(region, "PhysicalUnitsYDirection", 3)

                if delta_x is not None and delta_y is not None:
                    dx = float(delta_x)
                    dy = float(delta_y)
                    # Convert to mm (unit 3 is cm)
                    mult_x = 10.0 if unit_x == 3 else 1.0
                    mult_y = 10.0 if unit_y == 3 else 1.0
                    scale.pixel_spacing_x_mm = abs(dx * mult_x)
                    scale.pixel_spacing_y_mm = abs(dy * mult_y)
                    scale.calibrated = True
                    scale.calibration_method = "SequenceOfUltrasoundRegions (0018,6011)"
                    return scale
        except Exception as e:
            logger.warning(f"Error parsing SequenceOfUltrasoundRegions: {e}")

    # 3. Check Imager Pixel Spacing (0018, 1164)
    if "ImagerPixelSpacing" in ds and ds.ImagerPixelSpacing:
        try:
            spacing = [float(v) for v in ds.ImagerPixelSpacing]
            if len(spacing) >= 2:
                scale.pixel_spacing_y_mm = spacing[0]
                scale.pixel_spacing_x_mm = spacing[1]
                scale.calibrated = True
                scale.calibration_method = "ImagerPixelSpacing (0018,1164)"
                return scale
        except Exception as e:
            logger.warning(f"Error parsing ImagerPixelSpacing: {e}")

    return scale


def _normalize_pixel_array(pixel_array: np.ndarray, ds: FileDataset) -> np.ndarray:
    """Normalize and convert DICOM pixel array to standard 8-bit BGR image."""
    arr = pixel_array.copy()

    # Apply VOI LUT (Window Center / Window Width) if present
    try:
        arr = apply_voi_lut(arr, ds)
    except Exception:
        pass

    # Normalize depth to uint8
    if arr.dtype != np.uint8:
        min_val = float(arr.min())
        max_val = float(arr.max())
        if max_val > min_val:
            arr = ((arr - min_val) / (max_val - min_val) * 255.0).astype(np.uint8)
        else:
            arr = np.zeros(arr.shape, dtype=np.uint8)

    photometric = getattr(ds, "PhotometricInterpretation", "MONOCHROME2")

    # Invert MONOCHROME1 (0 is white, max is black)
    if photometric == "MONOCHROME1":
        arr = 255 - arr

    # Handle channels
    if arr.ndim == 2:
        # Grayscale -> 3-channel BGR
        bgr = cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
    elif arr.ndim == 3 and arr.shape[2] == 3:
        if photometric in ("YBR_FULL", "YBR_FULL_422", "YBR_PARTIAL_422"):
            try:
                # Convert YCbCr to BGR
                bgr = cv2.cvtColor(arr, cv2.COLOR_YCrCb2BGR)
            except Exception:
                bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
        else:
            # Assume RGB -> BGR
            bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
    elif arr.ndim == 3 and arr.shape[2] == 4:
        # RGBA -> BGR
        bgr = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)
    else:
        # Fallback slice or reshape
        bgr = cv2.cvtColor(arr.squeeze(), cv2.COLOR_GRAY2BGR)

    return bgr


def parse_dicom(
    source: Union[str, Path, bytes, io.BytesIO],
    frame_index: Optional[int] = None,
) -> Tuple[np.ndarray, DicomMetadata]:
    """Parse a DICOM ultrasound file into a standard BGR numpy array and structured metadata.

    Args:
        source: File path, raw bytes, or BytesIO buffer.
        frame_index: Optional frame index for multi-frame cine loops.
                     If None and multi-frame, picks the optimal representative middle frame.

    Returns:
        (bgr_image, metadata)
    """
    try:
        if isinstance(source, (str, Path)):
            ds: FileDataset = pydicom.dcmread(str(source), force=True)
        elif isinstance(source, bytes):
            ds = pydicom.dcmread(io.BytesIO(source), force=True)
        elif isinstance(source, io.BytesIO):
            source.seek(0)
            ds = pydicom.dcmread(source, force=True)
        else:
            raise DicomParseError(f"Unsupported input type: {type(source)}")
    except Exception as e:
        raise DicomParseError(f"Failed to read DICOM dataset: {e}") from e

    # Extract pixel data
    try:
        raw_pixels = ds.pixel_array
    except Exception as e:
        raise DicomParseError(f"Failed to decode DICOM pixel data: {e}") from e

    # Check for multi-frame Cine loop
    num_frames = getattr(ds, "NumberOfFrames", 1)
    if isinstance(num_frames, (str, bytes)):
        try:
            num_frames = int(num_frames)
        except Exception:
            num_frames = 1

    # Multi-frame array shape can be (Frames, H, W) or (Frames, H, W, Channels)
    is_multiframe = (raw_pixels.ndim == 4) or (raw_pixels.ndim == 3 and num_frames > 1 and raw_pixels.shape[0] == num_frames)

    selected_frame: np.ndarray
    if is_multiframe:
        total_frames = raw_pixels.shape[0]
        if frame_index is not None and 0 <= frame_index < total_frames:
            target_idx = frame_index
        else:
            # Pick middle frame (often most stable in ultrasound heart/liver cine)
            target_idx = total_frames // 2
        selected_frame = raw_pixels[target_idx]
        actual_num_frames = total_frames
    else:
        selected_frame = raw_pixels
        actual_num_frames = 1

    bgr_image = _normalize_pixel_array(selected_frame, ds)
    h, w = bgr_image.shape[:2]

    # Extract physical scale
    physical_scale = _extract_physical_scale(ds)

    # Transducer details
    freq = None
    if "TransducerFrequency" in ds:
        try:
            freq = float(ds.TransducerFrequency)
        except Exception:
            pass

    metadata = DicomMetadata(
        study_instance_uid=str(getattr(ds, "StudyInstanceUID", "")),
        series_instance_uid=str(getattr(ds, "SeriesInstanceUID", "")),
        sop_instance_uid=str(getattr(ds, "SOPInstanceUID", "")),
        modality=str(getattr(ds, "Modality", "US")),
        manufacturer=str(getattr(ds, "Manufacturer", "Unknown")),
        manufacturer_model=str(getattr(ds, "ManufacturerModelName", "Unknown")),
        transducer_frequency_mhz=freq,
        transducer_type=str(getattr(ds, "TransducerType", "Convex")),
        num_frames=actual_num_frames,
        image_width=w,
        image_height=h,
        photometric_interpretation=str(getattr(ds, "PhotometricInterpretation", "MONOCHROME2")),
        physical_scale=physical_scale,
        raw_tags={
            "PatientAge": str(getattr(ds, "PatientAge", "")),
            "PatientSex": str(getattr(ds, "PatientSex", "")),
            "BodyPartExamined": str(getattr(ds, "BodyPartExamined", "ABDOMEN")),
            "StudyDescription": str(getattr(ds, "StudyDescription", "")),
        },
    )

    logger.info(
        f"Parsed DICOM: {w}x{h}, {actual_num_frames} frames, {metadata.manufacturer} {metadata.manufacturer_model}, "
        f"Scale: {physical_scale.calibration_method} ({physical_scale.pixel_spacing_x_mm}x{physical_scale.pixel_spacing_y_mm} mm/px)"
    )

    return bgr_image, metadata
