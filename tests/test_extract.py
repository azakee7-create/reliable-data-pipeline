import csv
import json

import pytest

from src.extract import (
    ExtractionError,
    extract_records,
    extract_batches,
)


def test_csv_extraction(tmp_path, valid_record):
    path = tmp_path / "transactions.csv"

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=valid_record.keys(),
        )
        writer.writeheader()
        writer.writerow(valid_record)

    records = list(extract_records(path))

    assert len(records) == 1
    assert records[0]["transaction_id"] == "TXN-00000001"


def test_json_extraction(tmp_path, valid_record):
    path = tmp_path / "transactions.json"

    path.write_text(
        json.dumps([valid_record]),
        encoding="utf-8",
    )

    records = list(extract_records(path))

    assert records == [valid_record]


def test_batch_sizes(tmp_path, valid_record):
    path = tmp_path / "transactions.json"

    path.write_text(
        json.dumps([valid_record] * 25),
        encoding="utf-8",
    )

    batches = list(extract_batches(path, batch_size=10))

    assert [len(batch) for batch in batches] == [10, 10, 5]


def test_missing_file(tmp_path):
    with pytest.raises(ExtractionError):
        list(extract_records(tmp_path / "missing.csv"))


def test_unsupported_format(tmp_path):
    path = tmp_path / "transactions.txt"
    path.write_text("invalid")

    with pytest.raises(ExtractionError):
        list(extract_records(path))


def test_malformed_json(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{invalid json")

    with pytest.raises(ExtractionError):
        list(extract_records(path))


def test_invalid_batch_size(tmp_path):
    with pytest.raises(ValueError):
        list(extract_batches(tmp_path / "data.csv", 0))
