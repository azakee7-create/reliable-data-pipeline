import sqlite3

import pytest

from src import load
from src.validate import validate_record
from src.transform import transform_record


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "test.db"
    load.initialize_database(path)
    return path


@pytest.fixture
def transformed_record(valid_record):
    result = validate_record(valid_record)
    return transform_record(result.transaction)


def test_database_initialization(database):
    assert database.exists()
    assert load.get_transaction_count(database) == 0


def test_insert_transaction(database, transformed_record):
    result = load.load_batch(
        [transformed_record],
        database_path=database,
    )

    assert result.inserted == 1
    assert result.duplicates == 0
    assert load.get_transaction_count(database) == 1


def test_duplicate_prevention(database, transformed_record):
    result = load.load_batch(
        [transformed_record, transformed_record],
        database_path=database,
    )

    assert result.inserted == 1
    assert result.duplicates == 1


def test_idempotent_loading(database, transformed_record):
    first = load.load_batch(
        [transformed_record],
        database_path=database,
    )

    second = load.load_batch(
        [transformed_record],
        database_path=database,
    )

    assert first.inserted == 1
    assert second.inserted == 0
    assert second.duplicates == 1
    assert load.get_transaction_count(database) == 1


def test_atomic_rollback(database, transformed_record):
    invalid = transformed_record.copy()
    invalid["transaction_id"] = "TXN-00000002"
    invalid["quantity"] = -1

    with pytest.raises(sqlite3.IntegrityError):
        load.load_batch(
            [transformed_record, invalid],
            database_path=database,
        )

    assert load.get_transaction_count(database) == 0


def test_transient_failure_recovery(
    database,
    transformed_record,
    monkeypatch,
):
    original_connection = load.get_connection
    attempts = 0

    def unstable_connection(*args, **kwargs):
        nonlocal attempts
        attempts += 1

        if attempts <= 2:
            raise sqlite3.OperationalError(
                "database is locked"
            )

        return original_connection(*args, **kwargs)

    monkeypatch.setattr(
        load,
        "get_connection",
        unstable_connection,
    )

    result = load.load_batch(
        [transformed_record],
        database_path=database,
        max_retries=3,
        retry_delay=0,
    )

    assert result.retries == 2
    assert result.inserted == 1
    assert attempts == 3


def test_retry_exhaustion(
    database,
    transformed_record,
    monkeypatch,
):
    attempts = 0

    def unavailable_connection(*args, **kwargs):
        nonlocal attempts
        attempts += 1

        raise sqlite3.OperationalError(
            "database is locked"
        )

    monkeypatch.setattr(
        load,
        "get_connection",
        unavailable_connection,
    )

    with pytest.raises(sqlite3.OperationalError):
        load.load_batch(
            [transformed_record],
            database_path=database,
            max_retries=3,
            retry_delay=0,
        )

    assert attempts == 4


def test_permanent_failure_is_not_retried(
    database,
    transformed_record,
    monkeypatch,
):
    attempts = 0

    def broken_connection(*args, **kwargs):
        nonlocal attempts
        attempts += 1

        raise sqlite3.OperationalError(
            "no such table: transactions"
        )

    monkeypatch.setattr(
        load,
        "get_connection",
        broken_connection,
    )

    with pytest.raises(sqlite3.OperationalError):
        load.load_batch(
            [transformed_record],
            database_path=database,
            max_retries=3,
            retry_delay=0,
        )

    assert attempts == 1
