import uuid

from utils import compute_match_score, generate_job_id, is_allowed_file


def test_compute_match_score_returns_zero_for_empty_inputs() -> None:
    assert compute_match_score("", "hello") == 0
    assert compute_match_score("hello", "") == 0


def test_compute_match_score_returns_high_score_for_close_match() -> None:
    score = compute_match_score("hello world from ocr", "hello world")
    assert score >= 80


def test_is_allowed_file_is_case_insensitive() -> None:
    assert is_allowed_file("photo.JPEG", {"jpeg", "png"}) is True
    assert is_allowed_file("doc.txt", {"jpeg", "png"}) is False


def test_generate_job_id_is_valid_uuid() -> None:
    job_id = generate_job_id()
    parsed = uuid.UUID(job_id)
    assert str(parsed) == job_id
