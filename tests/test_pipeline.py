import json

from src import pipeline
from src.load import get_transaction_count


def test_complete_pipeline(tmp_path, valid_record):
    input_path = tmp_path / "transactions.json"
    database_path = tmp_path / "pipeline.db"
    quarantine_dir = tmp_path / "quarantine"
    report_dir = tmp_path / "reports"

    invalid = valid_record.copy()
    invalid["quantity"] = -1

    input_path.write_text(
        json.dumps([
            valid_record,
            valid_record,
            invalid,
        ]),
        encoding="utf-8",
    )

    report = pipeline.run_pipeline(
        input_file=input_path,
        database_path=database_path,
        batch_size=2,
        quarantine_dir=quarantine_dir,
        report_dir=report_dir,
    )

    assert report.status == "completed"
    assert report.records_read == 3
    assert report.valid_records == 2
    assert report.rejected_records == 1
    assert report.inserted_records == 1
    assert report.duplicate_records == 1
    assert report.batches_processed == 2
    assert report.database_total == 1

    quarantine_files = list(
        quarantine_dir.glob("*.jsonl")
    )

    assert len(quarantine_files) == 1

    rejected = [
        json.loads(line)
        for line in quarantine_files[0].read_text().splitlines()
    ]

    assert len(rejected) == 1
    assert rejected[0]["errors"]

    report_files = list(report_dir.glob("*.json"))

    assert len(report_files) == 1


def test_missing_input_failure(tmp_path):
    report = pipeline.run_pipeline(
        input_file=tmp_path / "missing.csv",
        database_path=tmp_path / "test.db",
        quarantine_dir=tmp_path / "quarantine",
        report_dir=tmp_path / "reports",
    )

    assert report.status == "failed"
    assert report.error is not None


def test_recovery_after_interruption(
    tmp_path,
    valid_record,
    monkeypatch,
):
    input_path = tmp_path / "transactions.json"
    database_path = tmp_path / "recovery.db"

    records = []

    for index in range(1, 6):
        record = valid_record.copy()
        record["transaction_id"] = f"TXN-{index:08d}"
        records.append(record)

    input_path.write_text(
        json.dumps(records),
        encoding="utf-8",
    )

    original_load = pipeline.load_batch
    calls = 0

    def interrupted_load(*args, **kwargs):
        nonlocal calls
        calls += 1

        if calls == 2:
            raise RuntimeError("Simulated interruption")

        return original_load(*args, **kwargs)

    monkeypatch.setattr(
        pipeline,
        "load_batch",
        interrupted_load,
    )

    settings = {
        "input_file": input_path,
        "database_path": database_path,
        "batch_size": 2,
        "quarantine_dir": tmp_path / "quarantine",
        "report_dir": tmp_path / "reports",
    }

    failed = pipeline.run_pipeline(**settings)

    assert failed.status == "failed"
    assert get_transaction_count(database_path) == 2

    monkeypatch.setattr(
        pipeline,
        "load_batch",
        original_load,
    )

    recovered = pipeline.run_pipeline(**settings)

    assert recovered.status == "completed"
    assert recovered.inserted_records == 3
    assert recovered.duplicate_records == 2
    assert recovered.database_total == 5
