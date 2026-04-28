from pathlib import Path

import numpy as np

import processor


def test_extract_from_image_uses_ocr_pipeline(monkeypatch) -> None:
    monkeypatch.setattr(processor, "_ensure_ocr_available", lambda: None)
    monkeypatch.setattr(processor.cv2, "imread", lambda _: np.zeros((3, 3, 3), dtype=np.uint8))
    monkeypatch.setattr(processor.cv2, "cvtColor", lambda img, _: img)

    class FakeTesseract:
        @staticmethod
        def image_to_string(_):
            return "  ocr text  "

    monkeypatch.setattr(processor, "pytesseract", FakeTesseract)

    extracted = processor.extract_from_image(Path("unused.png"))
    assert extracted == "ocr text"


def test_extract_from_pdf_returns_empty_on_reader_error(monkeypatch, tmp_path) -> None:
    def _raise(_):
        raise RuntimeError("bad pdf")

    monkeypatch.setattr(processor.pdfplumber, "open", _raise)
    out = processor.extract_from_pdf(tmp_path / "broken.pdf")
    assert out == ""
