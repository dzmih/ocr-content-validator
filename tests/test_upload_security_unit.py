import io

from werkzeug.datastructures import FileStorage

from utils import validate_uploaded_file


def _file_storage(data: bytes, filename: str, mimetype: str) -> FileStorage:
    return FileStorage(stream=io.BytesIO(data), filename=filename, content_type=mimetype)


def test_validate_uploaded_file_accepts_valid_png() -> None:
    file = _file_storage(b"\x89PNG\r\n\x1a\nabc", "ok.png", "image/png")
    ok, err = validate_uploaded_file(file, {"png", "jpg", "jpeg", "pdf", "mp4"}, 1024)
    assert ok is True
    assert err is None


def test_validate_uploaded_file_rejects_signature_mismatch() -> None:
    file = _file_storage(b"%PDF-1.4 test", "wrong.png", "image/png")
    ok, err = validate_uploaded_file(file, {"png", "jpg", "jpeg", "pdf", "mp4"}, 1024)
    assert ok is False
    assert "signature mismatch" in err


def test_validate_uploaded_file_rejects_mime_mismatch() -> None:
    file = _file_storage(b"\x89PNG\r\n\x1a\nabc", "ok.png", "application/pdf")
    ok, err = validate_uploaded_file(file, {"png", "jpg", "jpeg", "pdf", "mp4"}, 1024)
    assert ok is False
    assert "Invalid MIME type" in err


def test_validate_uploaded_file_rejects_oversized() -> None:
    file = _file_storage(b"\x89PNG\r\n\x1a\n" + b"a" * 50, "ok.png", "image/png")
    ok, err = validate_uploaded_file(file, {"png", "jpg", "jpeg", "pdf", "mp4"}, 16)
    assert ok is False
    assert "too large" in err
