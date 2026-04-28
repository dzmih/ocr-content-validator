import io

import app as app_module


MIN_PNG = b"\x89PNG\r\n\x1a\n" + b"test"


class _Capture:
    def __init__(self) -> None:
        self.calls = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))



def test_health_endpoint() -> None:
    client = app_module.app.test_client()
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json() == {"status": "healthy"}



def test_validate_requires_file() -> None:
    client = app_module.app.test_client()
    res = client.post("/validate", data={"description": "x"})
    assert res.status_code == 400



def test_validate_enqueues_job(monkeypatch, tmp_path) -> None:
    client = app_module.app.test_client()
    app_module.app.config["UPLOAD_FOLDER"] = tmp_path

    monkeypatch.setattr(app_module, "generate_job_id", lambda: "job-1")

    create_job_capture = _Capture()
    monkeypatch.setattr(app_module, "create_job", create_job_capture)
    monkeypatch.setattr(app_module, "enqueue_process_upload", lambda *args: "rq-123")

    res = client.post(
        "/validate",
        data={
            "description": "hello",
            "file": (io.BytesIO(MIN_PNG), "a.png", "image/png"),
        },
        content_type="multipart/form-data",
    )

    body = res.get_json()
    assert res.status_code == 202
    assert body["job_id"] == "job-1"
    assert body["queue_job_id"] == "rq-123"
    assert len(create_job_capture.calls) == 1



def test_validate_handles_queue_failure(monkeypatch, tmp_path) -> None:
    client = app_module.app.test_client()
    app_module.app.config["UPLOAD_FOLDER"] = tmp_path

    monkeypatch.setattr(app_module, "generate_job_id", lambda: "job-2")
    monkeypatch.setattr(app_module, "create_job", lambda _job_id: None)

    fail_capture = _Capture()
    monkeypatch.setattr(app_module, "fail_job", fail_capture)

    def _raise(*_args):
        raise RuntimeError("redis down")

    monkeypatch.setattr(app_module, "enqueue_process_upload", _raise)

    res = client.post(
        "/validate",
        data={
            "description": "hello",
            "file": (io.BytesIO(MIN_PNG), "a.png", "image/png"),
        },
        content_type="multipart/form-data",
    )

    body = res.get_json()
    assert res.status_code == 503
    assert body["job_id"] == "job-2"
    assert "error" in body
    assert len(fail_capture.calls) == 1



def test_status_not_found(monkeypatch) -> None:
    client = app_module.app.test_client()
    monkeypatch.setattr(app_module, "get_job", lambda _job_id: None)

    res = client.get("/status/missing")
    assert res.status_code == 404



def test_status_found(monkeypatch) -> None:
    client = app_module.app.test_client()
    monkeypatch.setattr(
        app_module,
        "get_job",
        lambda _job_id: {
            "status": "completed",
            "result": {"is_valid": True, "confidence_score": 99, "extracted_length": 10},
        },
    )

    res = client.get("/status/job-ok")
    assert res.status_code == 200
    assert res.get_json()["status"] == "completed"


def test_openapi_endpoint() -> None:
    client = app_module.app.test_client()
    res = client.get("/openapi.json")
    body = res.get_json()

    assert res.status_code == 200
    assert body["openapi"].startswith("3.")
    assert "/validate" in body["paths"]


def test_docs_endpoint() -> None:
    client = app_module.app.test_client()
    res = client.get("/docs")

    assert res.status_code == 200
    assert "swagger-ui" in res.get_data(as_text=True)
