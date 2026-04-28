import cv2
import pdfplumber
import numpy as np
from moviepy.editor import VideoFileClip
from pathlib import Path
import os
import time

from config import MATCH_THRESHOLD, VIDEO_SAMPLE_RATE, TESSERACT_CMD
from db import complete_job, fail_job, set_job_timing
from observability import get_logger
from utils import compute_match_score

# Configure pytesseract once on import.
try:
    import pytesseract
    if TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
except Exception as e:
    print(f"Warning: pytesseract import failed: {e}")
    pytesseract = None

logger = get_logger("worker.processor")

def _ensure_ocr_available() -> None:
    if pytesseract is None:
        raise RuntimeError("pytesseract is not available in the current environment")

    configured_cmd = getattr(pytesseract.pytesseract, "tesseract_cmd", None)
    if not configured_cmd:
        raise RuntimeError("Tesseract executable is not configured")

    if not Path(configured_cmd).exists() and not os.path.basename(configured_cmd).lower() == "tesseract":
        raise RuntimeError(f"Tesseract executable not found: {configured_cmd}")

def extract_from_image(filepath: Path) -> str:
    _ensure_ocr_available()
    img = cv2.imread(str(filepath))
    if img is None:
        return ""
    
    # convert to grayscale to improve ocr accuracy
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    text = pytesseract.image_to_string(gray)
    return text.strip()

def extract_from_pdf(filepath: Path) -> str:
    text_chunks =[]
    try:
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_chunks.append(page_text)
    except Exception:
        # handle corrupt pdfs
        pass
    return " ".join(text_chunks)

def extract_from_video(filepath: Path) -> str:
    _ensure_ocr_available()
    text_chunks =[]
    clip = None
    try:
        clip = VideoFileClip(str(filepath))
        duration = int(clip.duration)
        
        # sample frames periodically to prevent memory bloat
        for t in range(0, duration, VIDEO_SAMPLE_RATE):
            frame = clip.get_frame(t)
            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            out = pytesseract.image_to_string(gray)
            if out.strip():
                text_chunks.append(out.strip())
                
    except Exception:
        # fix: catch broken streams/codecs
        pass
    finally:
        if clip is not None:
            clip.close()
    return " ".join(text_chunks)

def process_upload(job_id: str, filepath: Path, description: str) -> None:
    started = time.perf_counter()
    ext = filepath.suffix.lower()
    extracted_text = ""

    logger.info(
        "process.start",
        extra={"event": "process.start", "job_id": job_id, "ext": ext, "filepath": str(filepath)},
    )

    try:
        if ext in [".png", ".jpg", ".jpeg"]:
            extracted_text = extract_from_image(filepath)
        elif ext == ".pdf":
            extracted_text = extract_from_pdf(filepath)
        elif ext == ".mp4":
            extracted_text = extract_from_video(filepath)

        score = compute_match_score(extracted_text, description)
        
        complete_job(
            job_id,
            {
                "is_valid": score >= MATCH_THRESHOLD,
                "confidence_score": score,
                "extracted_length": len(extracted_text),
            },
        )
        logger.info(
            "process.completed",
            extra={
                "event": "process.completed",
                "job_id": job_id,
                "ext": ext,
                "confidence_score": score,
                "extracted_length": len(extracted_text),
            },
        )
    except Exception as e:
        # fail gracefully
        fail_job(job_id, str(e))
        logger.error(
            "process.failed",
            extra={"event": "process.failed", "job_id": job_id, "ext": ext, "error": str(e)},
        )
    finally:
        elapsed_ms = (time.perf_counter() - started) * 1000
        set_job_timing(job_id, elapsed_ms)
        logger.info(
            "process.timing",
            extra={"event": "process.timing", "job_id": job_id, "processing_ms": round(elapsed_ms, 2)},
        )

        # cleanup local disk; on Windows file handles may need a short delay.
        for _ in range(3):
            try:
                if filepath.exists():
                    filepath.unlink()
                break
            except PermissionError:
                time.sleep(0.2)