from pathlib import Path

import processor


class FakePath:
    suffix = ".mp4"

    def __init__(self) -> None:
        self.unlink_calls = 0

    def exists(self) -> bool:
        return True

    def unlink(self) -> None:
        self.unlink_calls += 1
        if self.unlink_calls < 3:
            raise PermissionError("locked")



def test_regression_tesseract_failure_marks_job_failed(monkeypatch, tmp_path) -> None:
    file_path = tmp_path / "x.png"
    file_path.write_bytes(b"x")

    monkeypatch.setattr(
        processor,
        "extract_from_image",
        lambda _p: (_ for _ in ()).throw(RuntimeError("Tesseract executable not found")),
    )

    failed = {}
    monkeypatch.setattr(processor, "fail_job", lambda job_id, err: failed.update({"job_id": job_id, "err": err}))
    monkeypatch.setattr(processor, "complete_job", lambda *_args, **_kwargs: None)

    processor.process_upload("job-tess", file_path, "hello")

    assert failed["job_id"] == "job-tess"
    assert "Tesseract" in failed["err"]



def test_regression_video_cleanup_retries_on_locked_file(monkeypatch) -> None:
    fake_path = FakePath()

    monkeypatch.setattr(processor, "extract_from_video", lambda _p: "some text")
    monkeypatch.setattr(processor, "compute_match_score", lambda *_args: 70)

    completed = {}
    monkeypatch.setattr(processor, "complete_job", lambda job_id, result: completed.update({"job_id": job_id, "result": result}))
    monkeypatch.setattr(processor, "fail_job", lambda *_args, **_kwargs: None)

    processor.process_upload("job-video", fake_path, "some")

    assert completed["job_id"] == "job-video"
    assert completed["result"]["is_valid"] is True
    assert fake_path.unlink_calls == 3
