from pydantic import BaseModel
from typing import List, Optional
from enum import Enum

class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class OverlayType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"

class OverlayMetadata(BaseModel):
    type: OverlayType
    content: str  # Text content, image path, or video path
    x: float  # X position (0-1, relative to video width)
    y: float  # Y position (0-1, relative to video height)
    start_time: float  # Start time in seconds
    end_time: float  # End time in seconds
    width: Optional[float] = None  # Width (0-1, relative to video)
    height: Optional[float] = None  # Height (0-1, relative to video)
    font_size: Optional[int] = 24  # For text overlays
    color: Optional[str] = "white"  # For text overlays

class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    progress: Optional[float] = 0.0
    message: Optional[str] = None
    error: Optional[str] = None