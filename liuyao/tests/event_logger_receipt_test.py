from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path


def _module():
    path = Path(__file__).parents[1] / "scripts" / "event_logger.py"
    spec = spec_from_file_location("yi_liuyao_event_logger_receipt", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_receipt_is_stable_and_duplicate_write_is_idempotent(tmp_path, monkeypatch):
    logger = _module()
    log_path = tmp_path / "events.jsonl"
    monkeypatch.setattr(logger, "get_log_path", lambda: log_path)
    result = {
        "question": "合成日志收据自检",
        "method": "manual",
        "original_hexagram": {"name": "乾"},
        "changed_hexagram": None,
        "divination_time": {"datetime": "2027-01-01T00:00:00+00:00"},
    }
    first = logger.log_divination(
        result, person_key="p-1", subject_key="subject-1", event_key="event-1",
        role="asker", source="test",
    )
    second = logger.log_divination(
        result, person_key="p-1", subject_key="subject-1", event_key="event-1",
        role="asker", source="test",
    )
    rows = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
    assert first == second
    assert len(rows) == 1
    assert rows[0]["receipt"] == logger.compute_unit_receipt(
        person_key="p-1", subject_key="subject-1", event_key="event-1",
        role="asker", source="test", result_hash=rows[0]["result_hash"],
    )
    assert len(rows[0]["receipt"]) == 64


def test_receipt_is_blank_without_complete_identity():
    logger = _module()
    assert logger.compute_unit_receipt(
        person_key="", subject_key="subject-1", event_key="event-1",
        role="asker", source="test", result_hash="h",
    ) == ""


def test_missing_event_key_is_not_filled_and_receipt_stays_blank(tmp_path, monkeypatch):
    logger = _module()
    log_path = tmp_path / "events.jsonl"
    monkeypatch.setattr(logger, "get_log_path", lambda: log_path)
    result = {
        "question": "合成日志收据自检",
        "method": "manual",
        "original_hexagram": {"name": "乾"},
        "changed_hexagram": None,
        "divination_time": {"datetime": "2027-01-01T00:00:00+00:00"},
    }
    logger.log_divination(result, person_key="p-1", subject_key="subject-1",
                          role="asker", source="test")
    logger.log_divination(result, person_key="p-1", subject_key="subject-1",
                          role="asker", source="test")
    rows = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 2
    assert all(row["event_key"] == "" and row["receipt"] == "" for row in rows)
