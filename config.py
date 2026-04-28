from pathlib import Path
import os
import shutil

# paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR)))
UPLOAD_FOLDER = Path(os.getenv("UPLOAD_FOLDER", str(DATA_DIR / "uploads")))
DB_PATH = Path(os.getenv("DB_PATH", str(DATA_DIR / "jobs.db")))

# app config
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "pdf", "mp4"}
MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50mb limit
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
RQ_QUEUE_NAME = os.getenv("RQ_QUEUE_NAME", "validation")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
PROCESSING_TIMEOUT_SECONDS = int(os.getenv("PROCESSING_TIMEOUT_SECONDS", "600"))

# validation config
MATCH_THRESHOLD = 60  # minimum fuzz score to pass validation
VIDEO_SAMPLE_RATE = 2  # extract 1 frame every 2 seconds

# OCR config
TESSERACT_CMD = os.getenv("TESSERACT_CMD") or shutil.which("tesseract")
if not TESSERACT_CMD:
	# Common Windows install locations.
	for candidate in (
		r"C:\Users\User1\AppData\Local\Programs\Tesseract-OCR\tesseract.exe",
		r"C:\Program Files\Tesseract-OCR\tesseract.exe",
		r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
	):
		if Path(candidate).exists():
			TESSERACT_CMD = candidate
			break