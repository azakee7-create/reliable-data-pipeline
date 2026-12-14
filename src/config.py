
from pathlib import Path


# Project directories
BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
QUARANTINE_DIR = DATA_DIR / "quarantine"

LOG_DIR = BASE_DIR / "logs"
BENCHMARK_DIR = BASE_DIR / "benchmarks"

# Database configuration
DATABASE_PATH = PROCESSED_DATA_DIR / "transactions.db"

# Pipeline configuration
BATCH_SIZE = 1000
MAX_RETRIES = 3
RETRY_DELAY = 1.0

SUPPORTED_FORMATS = {".csv", ".json"}

VALID_CURRENCIES = {"USD", "EUR", "GBP", "CAD"}

VALID_STATUSES = {
    "completed",
    "pending",
    "cancelled",
}


def initialize_directories():
    """Create required runtime directories."""

    directories = [
        RAW_DATA_DIR,
        PROCESSED_DATA_DIR,
        QUARANTINE_DIR,
        LOG_DIR,
        BENCHMARK_DIR,
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
