
import logging
import sqlite3
import time

from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from src.config import (
    DATABASE_PATH,
    MAX_RETRIES,
    RETRY_DELAY,
)


logger = logging.getLogger(__name__)


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    product_id TEXT NOT NULL,
    category TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_cents INTEGER NOT NULL
        CHECK (unit_price_cents > 0),
    total_amount_cents INTEGER NOT NULL
        CHECK (total_amount_cents > 0),
    currency TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    status TEXT NOT NULL,
    loaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


INSERT_SQL = """
INSERT INTO transactions (
    transaction_id,
    customer_id,
    product_id,
    category,
    quantity,
    unit_price_cents,
    total_amount_cents,
    currency,
    timestamp,
    status
)
VALUES (
    :transaction_id,
    :customer_id,
    :product_id,
    :category,
    :quantity,
    :unit_price_cents,
    :total_amount_cents,
    :currency,
    :timestamp,
    :status
)
ON CONFLICT(transaction_id) DO NOTHING;
"""


@dataclass
class LoadResult:
    """Statistics for a database loading operation."""

    attempted: int = 0
    inserted: int = 0
    duplicates: int = 0
    retries: int = 0


def get_connection(database_path=DATABASE_PATH):
    """Create a configured SQLite connection."""

    connection = sqlite3.connect(
        str(database_path),
        timeout=5,
    )

    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")

    return connection


def initialize_database(database_path=DATABASE_PATH):
    """Create the database schema and indexes."""

    database_path = Path(database_path)
    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with closing(get_connection(database_path)) as connection:
        connection.execute("PRAGMA journal_mode = WAL")

        with connection:
            connection.execute(CREATE_TABLE_SQL)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_customer
                ON transactions(customer_id)
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_timestamp
                ON transactions(timestamp)
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_category
                ON transactions(category)
            """)

    logger.info(
        "Database initialized: %s",
        database_path,
    )


def is_retryable_error(error):
    """Identify temporary SQLite locking errors."""

    error_code = getattr(
        error,
        "sqlite_errorcode",
        None,
    )

    if error_code is not None:
        return (error_code & 0xFF) in (
            sqlite3.SQLITE_BUSY,
            sqlite3.SQLITE_LOCKED,
        )

    message = str(error).lower()

    return "locked" in message or "busy" in message


def load_batch(
    records,
    database_path=DATABASE_PATH,
    max_retries=MAX_RETRIES,
    retry_delay=RETRY_DELAY,
):
    """Insert a batch with duplicate protection and retries."""

    if max_retries < 0:
        raise ValueError("Max retries cannot be negative.")

    if retry_delay < 0:
        raise ValueError("Retry delay cannot be negative.")

    records = list(records)

    result = LoadResult(attempted=len(records))

    if not records:
        return result

    for attempt in range(max_retries + 1):

        try:
            with closing(
                get_connection(database_path)
            ) as connection:

                with connection:
                    cursor = connection.executemany(
                        INSERT_SQL,
                        records,
                    )

                    inserted = cursor.rowcount

            result.inserted = inserted

            result.duplicates = (
                result.attempted - result.inserted
            )

            logger.info(
                "Batch loaded: inserted=%s duplicates=%s",
                result.inserted,
                result.duplicates,
            )

            return result

        except sqlite3.OperationalError as error:

            if (
                not is_retryable_error(error)
                or attempt >= max_retries
            ):
                logger.exception(
                    "Database loading failed."
                )
                raise

            result.retries += 1

            delay = retry_delay * (2 ** attempt)

            logger.warning(
                "Temporary database failure. "
                "Retry %s/%s in %.2f seconds.",
                result.retries,
                max_retries,
                delay,
            )

            time.sleep(delay)

    raise RuntimeError("Database loading did not complete.")


def get_transaction_count(database_path=DATABASE_PATH):
    """Return the total number of stored transactions."""

    with closing(
        get_connection(database_path)
    ) as connection:

        cursor = connection.execute(
            "SELECT COUNT(*) FROM transactions"
        )

        return cursor.fetchone()[0]
