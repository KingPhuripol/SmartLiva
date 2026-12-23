"""Request schema for saved reviews."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class FeedbackRequest(BaseModel):
    filename: str
    original_image: str  # Base64 string
    ai_prediction: Dict[str, Any]
    status: str  # 'Approve', 'Edit', 'Reject'
    doctor_note: Optional[str] = ""
    doctor_label: Optional[Dict[str, Any]] = None
