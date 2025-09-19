from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.jobs import Job
from app.schemas.job_schemas import JobStatus
import json

class JobManager:
    def __init__(self):
        pass
    
    def create_job(self, job_id: str, video_path: str, overlay_data: list) -> Job:
        """Create a new job record"""
        db = SessionLocal()
        try:
            job = Job(
                job_id=job_id,
                status=JobStatus.PENDING,
                video_path=video_path,
                overlay_data=json.dumps(overlay_data)
            )
            db.add(job)
            db.commit()
            db.refresh(job)
            return job
        finally:
            db.close()
    
    def get_job(self, job_id: str) -> Job:
        """Get job by ID"""
        db = SessionLocal()
        try:
            return db.query(Job).filter(Job.job_id == job_id).first()
        finally:
            db.close()
    
    def update_job(self, job_id: str, **kwargs) -> bool:
        """Update job fields"""
        db = SessionLocal()
        try:
            job = db.query(Job).filter(Job.job_id == job_id).first()
            if job:
                for key, value in kwargs.items():
                    if hasattr(job, key):
                        setattr(job, key, value)
                db.commit()
                return True
            return False
        finally:
            db.close()