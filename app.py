from flask import Flask, request, jsonify, Response
from pathlib import Path
import json

from config import UPLOAD_FOLDER, ALLOWED_EXTENSIONS, MAX_CONTENT_LENGTH, LOG_LEVEL
from db import init_db, create_job, get_job, fail_job, get_metrics
from observability import setup_logging, get_logger
from task_queue import enqueue_process_upload
from utils import generate_job_id, validate_uploaded_file

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

setup_logging(LOG_LEVEL)
logger = get_logger("api")

# ensure upload folder exists
UPLOAD_FOLDER.mkdir(exist_ok=True)
init_db()
OPENAPI_PATH = Path(__file__).resolve().parent / "openapi.json"


@app.route("/validate", methods=["POST"])
def validate():
    """Validate file content against description"""
    logger.info("validate.request", extra={"event": "validate.request"})
    
    # check if file is in request
    if "file" not in request.files:
        logger.warning("validate.no_file", extra={"event": "validate.no_file"})
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files["file"]
    description = request.form.get("description", "")
    
    if file.filename == "":
        logger.warning("validate.empty_filename", extra={"event": "validate.empty_filename"})
        return jsonify({"error": "No file selected"}), 400
    
    if not description:
        logger.warning("validate.no_description", extra={"event": "validate.no_description"})
        return jsonify({"error": "No description provided"}), 400
    
    ok, validation_error = validate_uploaded_file(file, ALLOWED_EXTENSIONS, MAX_CONTENT_LENGTH)
    if not ok:
        logger.warning(
            "validate.bad_upload",
            extra={"event": "validate.bad_upload", "file_name": file.filename, "error": validation_error},
        )
        return jsonify({"error": validation_error}), 400
    
    # generate unique job id
    job_id = generate_job_id()
    
    # save file
    filepath = Path(app.config["UPLOAD_FOLDER"]) / f"{job_id}_{file.filename}"
    file.save(str(filepath))
    create_job(job_id)

    try:
        queue_job_id = enqueue_process_upload(job_id, filepath, description)
        logger.info(
            "validate.enqueued",
            extra={
                "event": "validate.enqueued",
                "job_id": job_id,
                "queue_job_id": queue_job_id,
                "file_name": file.filename,
            },
        )
    except Exception as e:
        fail_job(job_id, f"Queue enqueue failed: {e}")
        if filepath.exists():
            filepath.unlink(missing_ok=True)
        logger.error(
            "validate.enqueue_failed",
            extra={"event": "validate.enqueue_failed", "job_id": job_id, "error": str(e)},
        )
        return jsonify({"error": "Queue is unavailable", "job_id": job_id}), 503

    return jsonify({"job_id": job_id, "queue_job_id": queue_job_id}), 202


@app.route("/status/<job_id>", methods=["GET"])
def status(job_id):
    """Get validation status and result"""

    job = get_job(job_id)
    if job is None:
        logger.warning("status.not_found", extra={"event": "status.not_found", "job_id": job_id})
        return jsonify({"error": "Job not found"}), 404

    logger.info("status.ok", extra={"event": "status.ok", "job_id": job_id, "status": job.get("status")})

    return jsonify(job), 200


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint"""
    return jsonify({"status": "healthy"}), 200


@app.route("/metrics", methods=["GET"])
def metrics():
    """Operational metrics endpoint"""
    data = get_metrics()
    logger.info("metrics.read", extra={"event": "metrics.read", **data})
    return jsonify(data), 200


@app.route("/openapi.json", methods=["GET"])
def openapi_spec():
        """OpenAPI specification"""
        with OPENAPI_PATH.open("r", encoding="utf-8") as f:
                spec = json.load(f)
        return jsonify(spec), 200


@app.route("/docs", methods=["GET"])
def docs():
        """Swagger UI"""
        html = """
<!doctype html>
<html>
    <head>
        <meta charset=\"utf-8\" />
        <title>API Docs</title>
        <link rel=\"stylesheet\" href=\"https://unpkg.com/swagger-ui-dist@5/swagger-ui.css\" />
    </head>
    <body>
        <div id=\"swagger-ui\"></div>
        <script src=\"https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js\"></script>
        <script>
            window.onload = () => {
                window.SwaggerUIBundle({
                    url: '/openapi.json',
                    dom_id: '#swagger-ui'
                });
            };
        </script>
    </body>
</html>
        """.strip()
        return Response(html, mimetype="text/html")


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
