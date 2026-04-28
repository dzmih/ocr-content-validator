# Local AI Content Validator

A lightweight, asynchronous Flask backend that extracts text and context from files (Images, PDFs, MP4s) locally using OCR, and fuzzily matches it against a user-provided text description to validate content integrity.

No external AI APIs are used. Processing runs entirely local.

## System Dependencies

Before running the python app, you **must** install Tesseract OCR on your system.

**Ubuntu/Debian:**

```bash
sudo apt-get update
sudo apt-get install tesseract-ocr ffmpeg libsm6 libxext6
```

## Docker

Run the whole stack with Docker Compose:

```bash
docker compose up --build
```

Services:

- `app` - Flask API on `http://127.0.0.1:5000`
- `worker` - RQ worker for background jobs
- `redis` - queue backend

Useful endpoints:

- `GET /docs` - Swagger UI
- `GET /openapi.json` - OpenAPI spec
- `GET /metrics` - operational metrics
