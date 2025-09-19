import asyncio
import subprocess
import os
import json
import tempfile
import shutil
from typing import List, Dict, Callable, Optional
from PIL import Image, ImageDraw, ImageFont
import logging

from app.core.config import settings
from app.schemas.job_schemas import OverlayMetadata, OverlayType

import shutil
FFMPEG_BIN = r"C:\ffmpeg\bin\ffmpeg.exe"


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ffmpeg_path = r"C:\ffmpeg\bin\ffmpeg.exe"
ffprobe_path = r"C:\ffmpeg\bin\ffprobe.exe"
output_dir = r"E:\projects\butter-cut\backend\output"  # your output folder


class VideoProcessor:
    def __init__(self):
        self.ffmpeg_path = settings.ffmpeg_path
        self.output_dir = settings.output_dir
        
    async def process_video(
        self,
        job_id: str,
        video_path: str,
        overlays: List[Dict] | str,
        progress_callback: Callable[[float], None] = None
    ) -> str:
        """
        Process video with overlays using FFmpeg
        """
        try:
            logger.info(f"Starting video processing for job {job_id}")

            # 🔑 Ensure overlays is a Python list of dicts
            if isinstance(overlays, str):
                overlays = json.loads(overlays)

            # Get video info
            video_info = await self._get_video_info(video_path)
            duration = float(video_info.get('duration', 0))
            width = int(video_info.get('width', 1920))
            height = int(video_info.get('height', 1080))

            if progress_callback:
                progress_callback(20)

            # Create temporary directory for processing
            with tempfile.TemporaryDirectory() as temp_dir:
                text_overlays = [o for o in overlays if o.get('type') == 'text']
                image_overlays = [o for o in overlays if o.get('type') == 'image']
                video_overlays = [o for o in overlays if o.get('type') == 'video']

                if progress_callback:
                    progress_callback(30)

                # Build FFmpeg filter complex
                filter_complex = await self._build_filter_complex(
                    video_path, overlays, width, height, temp_dir
                )

                if progress_callback:
                    progress_callback(50)

                # Output path
                output_path = os.path.join(self.output_dir, f"edited_{job_id}.mp4")

                # Build FFmpeg command
                cmd = await self._build_ffmpeg_command(
                    video_path, overlays, filter_complex, output_path, temp_dir
                )

                if progress_callback:
                    progress_callback(60)

                # Execute FFmpeg with progress tracking
                await self._execute_ffmpeg(cmd, duration, progress_callback, 60, 95)

                if progress_callback:
                    progress_callback(100)

                logger.info(f"Video processing completed for job {job_id}")
                return output_path

        except Exception as e:
            logger.error(f"Video processing failed for job {job_id}", exc_info=True)
            raise
    
    async def _get_video_info(self, video_path: str) -> Dict:
        """Get video information using ffprobe (cross-platform safe)."""
        cmd = [
           settings.ffprobe_path,
           '-v', 'quiet',
           '-print_format', 'json',
           '-show_format',
           '-show_streams',
            video_path
        ]

        def run():
           return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        process = await asyncio.to_thread(run)

        if process.returncode != 0:
            raise RuntimeError(f"ffprobe failed: {process.stderr}")

        probe_data = json.loads(process.stdout)
        video_stream = next((s for s in probe_data['streams'] if s['codec_type'] == 'video'), None)

        if not video_stream:
            raise RuntimeError("No video stream found")

        return {
        'duration': float(probe_data['format']['duration']),
        'width': int(video_stream['width']),
        'height': int(video_stream['height']),
        'fps': eval(video_stream['r_frame_rate'])
    }

    
    async def _build_filter_complex(
        self,
        video_path: str,
        overlays: List[Dict],
        width: int,
        height: int,
        temp_dir: str
    ) -> str:
        """Build FFmpeg filter complex string"""
        filters = []
        input_count = 1  # Start with 1 for main video
        
        # Prepare text overlays
        text_filters = []
        for i, overlay in enumerate([o for o in overlays if o.get('type') == 'text']):
            text_filter = await self._create_text_overlay_filter(overlay, width, height, i)
            if text_filter:
                text_filters.append(text_filter)
        
        # Prepare image overlays
        image_filters = []
        image_inputs = []
        for i, overlay in enumerate([o for o in overlays if o.get('type') == 'image']):
            # For demo, create placeholder images if not provided
            image_path = await self._prepare_image_overlay(overlay, temp_dir, width, height)
            if image_path:
                image_inputs.append(image_path)
                image_filter = await self._create_image_overlay_filter(
                    overlay, input_count, width, height
                )
                image_filters.append(image_filter)
                input_count += 1
        
        # Prepare video overlays
        video_filters = []
        video_inputs = []
        for i, overlay in enumerate([o for o in overlays if o.get('type') == 'video']):
            # For demo, use placeholder or sample videos
            video_path = await self._prepare_video_overlay(overlay, temp_dir)
            if video_path:
                video_inputs.append(video_path)
                video_filter = await self._create_video_overlay_filter(
                    overlay, input_count, width, height
                )
                video_filters.append(video_filter)
                input_count += 1
        
        # Combine all filters
        base_label = "[0:v]"
        current_label = base_label
        
        # Apply text overlays
        for i, text_filter in enumerate(text_filters):
            output_label = f"[text{i}]"
            filters.append(f"{current_label}{text_filter}{output_label}")
            current_label = output_label
        
        # Apply image overlays
        for i, image_filter in enumerate(image_filters):
            input_label = f"[{i + 1}:v]"  # Image inputs start from index 1
            output_label = f"[img{i}]"
            filters.append(f"{current_label}{input_label}{image_filter}{output_label}")
            current_label = output_label
        
        # Apply video overlays
        for i, video_filter in enumerate(video_filters):
            input_idx = len(image_inputs) + i + 1
            input_label = f"[{input_idx}:v]"
            output_label = f"[vid{i}]"
            filters.append(f"{current_label}{input_label}{video_filter}{output_label}")
            current_label = output_label
        
        return ';'.join(filters) if filters else ""
    
    async def _create_text_overlay_filter(
        self, overlay: Dict, width: int, height: int, index: int
    ) -> str:
        """Create text overlay filter"""
        text = overlay.get('content', 'Sample Text')
        x = int(overlay.get('x', 0.5) * width)
        y = int(overlay.get('y', 0.5) * height)
        start_time = overlay.get('start_time', 0)
        end_time = overlay.get('end_time', 10)
        font_size = overlay.get('font_size', 24)
        color = overlay.get('color', 'white')
        
        # Escape special characters in text
        text = text.replace("'", "\\'").replace(":", "\\:")
        
        return (
            f"drawtext=text='{text}':x={x}:y={y}:"
            f"fontsize={font_size}:fontcolor={color}:"
            f"enable='between(t,{start_time},{end_time})'"
        )
    
    async def _create_image_overlay_filter(
        self, overlay: Dict, input_index: int, width: int, height: int
    ) -> str:
        """Create image overlay filter"""
        x = int(overlay.get('x', 0.1) * width)
        y = int(overlay.get('y', 0.1) * height)
        start_time = overlay.get('start_time', 0)
        end_time = overlay.get('end_time', 5)
        
        return (
            f"overlay={x}:{y}:"
            f"enable='between(t,{start_time},{end_time})'"
        )
    
    async def _create_video_overlay_filter(
        self, overlay: Dict, input_index: int, width: int, height: int
    ) -> str:
        """Create video overlay filter"""
        x = int(overlay.get('x', 0.7) * width)
        y = int(overlay.get('y', 0.7) * height)
        start_time = overlay.get('start_time', 0)
        end_time = overlay.get('end_time', 5)
        
        return (
            f"overlay={x}:{y}:"
            f"enable='between(t,{start_time},{end_time})'"
        )
    
    async def _prepare_image_overlay(
        self, overlay: Dict, temp_dir: str, width: int, height: int
    ) -> str:
        """Prepare image overlay (create placeholder if needed)"""
        content = overlay.get('content', '')
        
        # If content is a file path and exists, use it
        if content and os.path.exists(content):
            return content
        
        # Create a placeholder image
        overlay_width = int(overlay.get('width', 0.2) * width)
        overlay_height = int(overlay.get('height', 0.2) * height)
        
        image = Image.new('RGBA', (overlay_width, overlay_height), (255, 0, 0, 128))
        draw = ImageDraw.Draw(image)
        
        # Add text to placeholder
        text = content if content else "Image Overlay"
        try:
            font = ImageFont.truetype("arial.ttf", 20)
        except:
            font = ImageFont.load_default()
        
        # Center text
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (overlay_width - text_width) // 2
        y = (overlay_height - text_height) // 2
        
        draw.text((x, y), text, fill=(255, 255, 255, 255), font=font)
        
        # Save placeholder image
        image_path = os.path.join(temp_dir, f"image_overlay_{hash(content)}.png")
        image.save(image_path, "PNG")
        return image_path
    
    async def _prepare_video_overlay(self, overlay: Dict, temp_dir: str) -> str:
        """Prepare video overlay (create placeholder if needed)"""
        content = overlay.get('content', '')
        
        # If content is a file path and exists, use it
        if content and os.path.exists(content):
            return content
        
        # Create a placeholder video using FFmpeg
        placeholder_path = os.path.join(temp_dir, f"video_overlay_{hash(content)}.mp4")
        
        # Create a 5-second colored rectangle video
        cmd = [
    settings.ffmpeg_path,
    '-f', 'lavfi',
    '-i', 'color=blue:size=320x240:duration=5',
    '-f', 'lavfi',
    '-i', 'color=white:size=320x240:duration=5',
    '-filter_complex',
    "[0:v][1:v]blend=all_expr='if(mod(floor(T*2),2),A,B)':shortest=1",
    '-y',
    placeholder_path
]
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        await process.communicate()
        return placeholder_path
    
    async def _build_drawtext_filter(self, overlays: List[Dict], width: int, height: int) -> str:
        """Create drawtext filter for all text overlays"""
        text_filters = []
        for overlay in [o for o in overlays if o.get("type") == "text"]:
          text = overlay.get("content", "Sample Text")
          start_time = overlay.get("start_time", 0)
          end_time = overlay.get("end_time", 5)
          font_size = overlay.get("font_size", 32)
          color = overlay.get("color", "black")

        # Convert x/y coordinates to FFmpeg expression
          x = overlay.get("x")
          y = overlay.get("y")
          if x is None:
              x = "(w-text_w)/2"  # default center
          if y is None:
              y = "(h-text_h)/2"

        # Escape text
          text = text.replace("'", "\\'").replace(":", "\\:")

          filter_str = (
            f"drawtext=text='{text}':"
            f"x={x}:y={y}:"
            f"fontsize={font_size}:fontcolor={color}:"
            f"fontfile='C\\:/Windows/Fonts/arial.ttf':"
            f"enable='between(t,{start_time},{end_time})'"
        )
          text_filters.append(filter_str)

    # Combine multiple text overlays with comma (FFmpeg allows chaining)
        return ",".join(text_filters)


    async def _build_ffmpeg_command(
       self, video_path: str, overlays: List[Dict], filter_complex: str,
       output_path: str, temp_dir: str
    ) -> List[str]:
        drawtext_filter = (
        "drawtext=text='ASHISH KUNTHE':"
        "x=(w-text_w)/2:y=(h-text_h)/2:"
        "fontsize=32:fontcolor=black:"
        "fontfile='C\\:/Windows/Fonts/arial.ttf':"
        "enable='between(t,1,5)'"
    )

        cmd = [
        FFMPEG_BIN,
        "-y",
        "-i", video_path,
        "-vf", drawtext_filter,   # ✅ only vf, not filter_complex
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        output_path,
    ]
        return cmd

    
    async def _execute_ffmpeg(
        self,
        cmd: List[str],
        duration: float,
        progress_callback: Callable[[float], None] = None,
        start_progress: float = 0,
        end_progress: float = 100
    ):
        """Execute FFmpeg command with progress tracking (cross-platform safe)."""
        logger.info(f"Executing FFmpeg command: {' '.join(cmd)}")

        def run():
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            stderr_lines = []

            for line in process.stderr:
                line = line.strip()
                stderr_lines.append(line)

                if "time=" in line and duration > 0:
                    try:
                       time_str = line.split("time=")[1].split()[0]
                       current_time = self._parse_time(time_str)
                       progress_percent = min((current_time / duration) * 100, 100)

                       scaled_progress = start_progress + (progress_percent / 100) * (end_progress - start_progress)

                       if progress_callback:
                           progress_callback(scaled_progress)
                    except Exception:
                         pass

            process.wait()
            if process.returncode != 0:
               raise RuntimeError(f"FFmpeg failed: {stderr_lines[-20:]}")

        await asyncio.to_thread(run)

    
    def _parse_time(self, time_str: str) -> float:
        """Parse FFmpeg time string (HH:MM:SS.ss) to seconds"""
        try:
            parts = time_str.split(':')
            hours = float(parts[0])
            minutes = float(parts[1])
            seconds = float(parts[2])
            return hours * 3600 + minutes * 60 + seconds
        except:
            return 0.0

