from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite:///./video_editor.db"
    
    # File paths
    upload_dir: str = "uploads"
    output_dir: str = "outputs"
    
    # Processing
    max_file_size: int = 500 * 1024 * 1024  # 500MB
    allowed_video_formats: list = ['.mp4', '.avi', '.mov', '.mkv']
    
    # FFmpeg
    ffmpeg_path: str = r"C:\ffmpeg\bin\ffmpeg.exe"
    ffprobe_path: str = r"C:\ffmpeg\bin\ffprobe.exe"
    
    class Config:
        env_file = ".env"

settings = Settings()