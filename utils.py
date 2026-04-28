import uuid
from fuzzywuzzy import fuzz


EXTENSION_TO_MIME = {
    "png": {"image/png"},
    "jpeg": {"image/jpeg"},
    "jpg": {"image/jpeg"},
    "pdf": {"application/pdf"},
    "mp4": {"video/mp4"},
}


def _normalize_ext(ext: str) -> str:
    return "jpeg" if ext == "jpg" else ext


def _detect_signature(header: bytes) -> str | None:
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if header.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if header.startswith(b"%PDF-"):
        return "pdf"
    if len(header) >= 12 and header[4:8] == b"ftyp":
        return "mp4"
    return None


def _file_size_bytes(file_storage) -> int:
    stream = file_storage.stream
    current = stream.tell()
    stream.seek(0, 2)
    size = stream.tell()
    stream.seek(current)
    return size

def is_allowed_file(filename: str, allowed_exts: set) -> bool:
    # check if file extension is supported
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_exts


def validate_uploaded_file(file_storage, allowed_exts: set, max_size_bytes: int) -> tuple[bool, str | None]:
    if not file_storage or not file_storage.filename:
        return False, "No file selected"

    if "." not in file_storage.filename:
        return False, "File must have an extension"

    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    if ext not in allowed_exts:
        return False, f"File type not allowed. Supported: {', '.join(sorted(allowed_exts))}"

    try:
        size = _file_size_bytes(file_storage)
    except Exception:
        return False, "Unable to read file size"

    if size <= 0:
        return False, "Uploaded file is empty"

    if size > max_size_bytes:
        return False, f"File is too large. Max size is {max_size_bytes} bytes"

    stream = file_storage.stream
    current = stream.tell()
    stream.seek(0)
    header = stream.read(32)
    stream.seek(current)

    detected = _detect_signature(header)
    expected = _normalize_ext(ext)
    if detected is None:
        return False, "Unsupported or invalid file signature"
    if detected != expected:
        return False, f"File signature mismatch. Expected {expected}, got {detected}"

    mimetype = (file_storage.mimetype or "").lower()
    allowed_mimes = EXTENSION_TO_MIME.get(ext, set())
    if mimetype not in allowed_mimes:
        return False, f"Invalid MIME type for .{ext}: {mimetype}"

    return True, None

def generate_job_id() -> str:
    return str(uuid.uuid4())

def compute_match_score(extracted_text: str, description: str) -> int:
    # token_set_ratio is robust for partial matching against walls of ocr text
    if not extracted_text or not description:
        return 0
    return fuzz.token_set_ratio(description.lower(), extracted_text.lower())