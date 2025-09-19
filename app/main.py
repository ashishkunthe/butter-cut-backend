from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks,Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import os
import uuid
from datetime import datetime
import json

from app.core.config import settings
from app.core.database import engine, SessionLocal
from app.models.jobs import Base, Job
from app.schemas.job_schemas import JobResponse, OverlayMetadata, JobStatus
from app.services.video_processor import VideoProcessor
from app.services.job_manager import JobManager

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="Video Editor API",
    description="Backend API for video editing with overlays",
    version="1.0.0"
)

# Configure CORS for React Native frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
job_manager = JobManager()
video_processor = VideoProcessor()

# Ensure upload and output directories exist
os.makedirs("uploads", exist_ok=True)
os.makedirs("outputs", exist_ok=True)

class Overlay(BaseModel):
    type: str
    content: str
    x: float
    y: float
    start_time: float
    end_time: float
    font_size: int
    color: str

@app.get("/")
async def root():
    return {"message": "Video Editor API is running!"}

@app.post("/upload", response_model=JobResponse)
async def upload_video(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...),
    overlays: str = Form(None)   # overlays come as JSON string
):
    """
    Upload video and overlay metadata for processing
    """
    try:
        # Validate video file
        if not video.filename.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
            raise HTTPException(status_code=400, detail="Unsupported video format")

        # Generate unique job ID
        job_id = str(uuid.uuid4())

        # Save uploaded video
        os.makedirs("uploads", exist_ok=True)
        video_path = f"uploads/{job_id}_{video.filename}"
        with open(video_path, "wb") as buffer:
            content = await video.read()
            buffer.write(content)

        # 🔑 Parse overlay metadata
        overlay_data = []
        if overlays:
            try:
                overlay_data = json.loads(overlays)  # ensure list[dict]
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid overlay JSON")

        # Create job record
        job = job_manager.create_job(
            job_id=job_id,
            video_path=video_path,
            overlay_data=overlay_data
        )

        # Start background processing
        background_tasks.add_task(process_video_task, job_id)

        return JobResponse(
            job_id=job_id,
            status=JobStatus.PENDING,
            message="Video upload successful. Processing started."
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")
    
    
@app.get("/status/{job_id}", response_model=JobResponse)
async def get_job_status(job_id: str):
    """
    Get processing status for a job
    """
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JobResponse(
        job_id=job_id,
        status=job.status,
        progress=job.progress,
        message=job.message,
        error=job.error
    )

@app.get("/result/{job_id}")
async def get_result(job_id: str):
    """
    Download the processed video
    """
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Job not completed yet")
    
    if not job.output_path or not os.path.exists(job.output_path):
        raise HTTPException(status_code=404, detail="Output file not found")
    
    return FileResponse(
        job.output_path,
        media_type="video/mp4",
        filename=f"edited_{job_id}.mp4"
    )

async def process_video_task(job_id: str):
    """
    Background task to process video with overlays
    """
    try:
        job = job_manager.get_job(job_id)
        if not job:
            return
        
        # Update status to processing
        job_manager.update_job(job_id, status=JobStatus.PROCESSING, progress=10)
        
        # Process video with overlays
        output_path = await video_processor.process_video(
            job_id=job_id,
            video_path=job.video_path,
            overlays=job.overlay_data,
            progress_callback=lambda p: job_manager.update_job(job_id, progress=p)
        )
        
        # Update job as completed
        job_manager.update_job(
            job_id,
            status=JobStatus.COMPLETED,
            progress=100,
            output_path=output_path,
            message="Video processing completed successfully"
        )
        
    except Exception as e:
        job_manager.update_job(
            job_id,
            status=JobStatus.FAILED,
            error=str(e),
            message="Video processing failed"
        )

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
