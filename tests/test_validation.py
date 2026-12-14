import pytest

from src.validate import validate_record, validate_batch
from src.transform import transform_record


def test_valid_transaction(valid_record):
    result = validate_record(valid_record)

    assert result.is_valid
    assert result.transaction is not None
    assert result.errors == []


@pytest.mark.parametrize(
    "field,value",
    [
        ("quantity", -5),
        ("quantity", 0),
        ("quantity", True),
        ("quantity", 1.5),
        ("unit_price", "-49.99"),
        ("unit_price", "0"),
        ("unit_price", "12.345"),
        ("unit_price", "NaN"),
        ("timestamp", "invalid-date"),
        ("customer_id", None),
        ("product_id", ""),
        ("currency", "INVALID"),
        ("status", "unknown"),
    ],
)
def test_invalid_transaction(valid_record, field, value):
    valid_record[field] = value

    result = validate_record(valid_record)

    assert not result.is_valid
    assert result.errors


def test_missing_required_field(valid_record):
    del valid_record["customer_id"]

    result = validate_record(valid_record)

    assert not result.is_valid


def test_normalization(valid_record):
    valid_record["currency"] = " usd "
    valid_record["status"] = " COMPLETED "
    valid_record["transaction_id"] = " txn-00000001 "

    result = validate_record(valid_record)

    assert result.is_valid
    assert result.transaction.currency == "USD"
    assert result.transaction.status == "completed"
    assert result.transaction.transaction_id == "TXN-00000001"


def test_monetary_calculation(valid_record):
    result = validate_record(valid_record)

    transformed = transform_record(result.transaction)

    assert transformed["unit_price_cents"] == 4999
    assert transformed["total_amount_cents"] == 14997


def test_timestamp_normalization(valid_record):
    valid_record["timestamp"] = "2026-01-15T12:00:00-04:00"

    result = validate_record(valid_record)

    transformed = transform_record(result.transaction)

    assert transformed["timestamp"] == (
        "2026-01-15T16:00:00+00:00"
    )


def test_batch_validation(valid_record):
    invalid_record = valid_record.copy()
    invalid_record["quantity"] = -1

    valid, invalid = validate_batch([
        valid_record,
        invalid_record,
    ])

    assert len(valid) == 1
    assert len(invalid) == 1
    assert invalid[0]["errors"]
