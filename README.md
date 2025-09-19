# 🚀 Quick Start Guide - Backend Setup

## Step-by-Step Setup (5 minutes)

### 1. Prerequisites Check

```bash
# Check Python version (need 3.11+)
python --version

# Check if FFmpeg is installed
ffmpeg -version

# If FFmpeg not installed:
# Ubuntu/Debian: sudo apt install ffmpeg
# macOS: brew install ffmpeg
# Windows: Download from https://ffmpeg.org/download.html
```

### 2. Project Setup

```bash
# Create project directory
mkdir video-editor-backend
cd video-editor-backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate     # Windows
```

### 3. Install Dependencies

```bash
# Create requirements.txt
cat > requirements.txt << EOF
fastapi==0.104.1
uvicorn[standard]==0.24.0
sqlalchemy==2.0.23
pydantic==2.5.0
pydantic-settings==2.1.0
python-multipart==0.0.6
aiofiles==23.2.1
Pillow==10.1.0
psycopg2-binary==2.9.9
EOF

# Install dependencies
pip install -r requirements.txt
```

### 4. Create Project Structure

```bash
# Create directory structure
mkdir -p app/{models,schemas,services,api,core,utils}
mkdir -p uploads outputs logs scripts

# Create __init__.py files
touch app/__init__.py
touch app/models/__init__.py
touch app/schemas/__init__.py
touch app/services/__init__.py
touch app/api/__init__.py
touch app/core/__init__.py
touch app/utils/__init__.py
```

### 5. Copy Application Files

Copy all the code from the artifacts into their respective files:

- `app/main.py` - Main FastAPI application
- `app/core/config.py` - Configuration settings
- `app/core/database.py` - Database setup
- `app/models/job.py` - Database models
- `app/schemas/job_schemas.py` - Pydantic schemas
- `app/services/job_manager.py` - Job management service
- `app/services/video_processor.py` - Video processing service
- `app/utils/file_utils.py` - File utilities
- `Dockerfile` - Docker configuration
- `docker-compose.yml` - Docker Compose setup

### 6. Quick Test Run

```bash
# Start the server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Test in another terminal
curl http://localhost:8000/
# Should return: {"message": "Video Editor API is running!"}
```

### 7. Test with Sample Video

```bash
# Create a test script
cat > test_upload.py << 'EOF'
import requests
import json

# Test data
overlays = [
    {
        "type": "text",
        "content": "Sample Text Overlay",
        "x": 0.1,
        "y": 0.1,
        "start_time": 1.0,
        "end_time": 5.0,
        "font_size": 32,
        "color": "white"
    }
]

# Upload (replace with actual video file)
files = {'video': ('test.mp4', open('your_video.mp4', 'rb'), 'video/mp4')}
data = {'overlays': json.dumps(overlays)}

response = requests.post('http://localhost:8000/upload', files=files, data=data)
print(f"Upload response: {response.json()}")
EOF

# Run test (after adding a video file)
python test_upload.py
```

## 🐳 Docker Setup (Alternative)

### Option 1: Simple Docker Run

```bash
# Build image
docker build -t video-editor-backend .

# Run container
docker run -p 8000:8000 \
  -v $(pwd)/uploads:/app/uploads \
  -v $(pwd)/outputs:/app/outputs \
  video-editor-backend
```

### Option 2: Docker Compose

```bash
# Start with docker-compose
docker-compose up --build

# Access API at http://localhost:8000
```

## 📝 Environment Configuration

Create `.env` file:

```bash
cat > .env << EOF
DATABASE_URL=sqlite:///./video_editor.db
UPLOAD_DIR=uploads
OUTPUT_DIR=outputs
MAX_FILE_SIZE=524288000
FFMPEG_PATH=ffmpeg
EOF
```

## ✅ Verification Checklist

- [ ] Python 3.11+ installed
- [ ] FFmpeg installed and in PATH
- [ ] Virtual environment activated
- [ ] Dependencies installed
- [ ] Project structure created
- [ ] Server starts without errors
- [ ] Health check responds correctly
- [ ] Upload directories created

## 🔧 Common Issues & Solutions

### FFmpeg Not Found

```bash
# Check installation
which ffmpeg
ffmpeg -version

# Install if missing
sudo apt install ffmpeg  # Ubuntu/Debian
brew install ffmpeg      # macOS
```

### Port Already in Use

```bash
# Kill process on port 8000
sudo lsof -t -i tcp:8000 | xargs kill -9

# Or use different port
uvicorn app.main:app --host 0.0.0.0 --port 8001
```

### Permission Errors

```bash
# Fix directory permissions
chmod 755 uploads outputs logs
```

### Database Issues

```bash
# Remove and recreate database
rm -f video_editor.db

# Restart server to recreate
uvicorn app.main:app --reload
```

## 🚀 Next Steps

1. **Frontend Setup**: Set up React Native frontend
2. **Testing**: Test full upload → process → download flow
3. **Production**: Configure for production deployment
4. **Monitoring**: Add logging and monitoring
5. **Scaling**: Implement Redis for job queuing

## 📦 Production Deployment

### Using PM2 (Process Manager)

```bash
# Install PM2
npm install -g pm2

# Start with PM2
pm2 start "uvicorn app.main:app --host 0.0.0.0 --port 8000" --name video-editor-backend

# Monitor
pm2 status
pm2 logs video-editor-backend
```

### Using Systemd Service

```bash
# Create service file
sudo tee /etc/systemd/system/video-editor.service << EOF
[Unit]
Description=Video Editor Backend
After=network.target

[Service]
User=your-user
Group=your-group
WorkingDirectory=/path/to/your/project
ExecStart=/path/to/your/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Enable and start
sudo systemctl enable video-editor
sudo systemctl start video-editor
```

## 🎯 Testing Endpoints

### 1. Health Check

```bash
curl -X GET http://localhost:8000/
```

### 2. Upload Video

```bash
curl -X POST "http://localhost:8000/upload" \
  -F "video=@sample.mp4" \
  -F 'overlays=[{"type":"text","content":"Hello","x":0.1,"y":0.1,"start_time":1,"end_time":5}]'
```

### 3. Check Status

```bash
curl -X GET http://localhost:8000/status/YOUR_JOB_ID
```

### 4. Download Result

```bash
curl -X GET http://localhost:8000/result/YOUR_JOB_ID -o result.mp4
```

---

**Backend is now ready! Let's move to the React Native frontend setup.**
