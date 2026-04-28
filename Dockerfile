FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DATA_DIR=/data \
    REDIS_URL=redis://redis:6379/0 \
    RQ_QUEUE_NAME=validation \
    LOG_LEVEL=INFO \
    PROCESSING_TIMEOUT_SECONDS=600 \
    TESSERACT_CMD=/usr/bin/tesseract

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    ffmpeg \
    libsm6 \
    libxext6 \
    && rm -rf /var/lib/apt/lists/*

COPY requirments.txt /app/requirments.txt
RUN pip install --upgrade pip && pip install -r /app/requirments.txt

COPY . /app

RUN mkdir -p /data/uploads

EXPOSE 5000

CMD ["python", "app.py"]
