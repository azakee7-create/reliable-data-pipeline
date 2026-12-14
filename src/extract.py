
import csv
import json
import logging
from pathlib import Path
from typing import Any, Iterator

from src.config import SUPPORTED_FORMATS


logger = logging.getLogger(__name__)


class ExtractionError(Exception):
    """Raised when data extraction fails."""


def extract_csv(
    file_path: Path,
) -> Iterator[dict[str, Any]]:
    """Extract CSV records one at a time."""

    with file_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file, strict=True)

        if not reader.fieldnames:
            raise ExtractionError("CSV file has no header.")

        for row in reader:
            yield dict(row)


def extract_json(
    file_path: Path,
) -> Iterator[dict[str, Any]]:
    """Extract records from a JSON array."""

    with file_path.open(
        "r",
        encoding="utf-8-sig",
    ) as file:

        records = json.load(file)

        if not isinstance(records, list):
            raise ExtractionError(
                "JSON input must contain an array of records."
            )

        for index, record in enumerate(records, start=1):
            if not isinstance(record, dict):
                yield {
                    "_invalid_record": record,
                    "_record_number": index,
                }
            else:
                yield record


def extract_records(
    file_path: str | Path,
) -> Iterator[dict[str, Any]]:
    """Select the appropriate extraction method."""

    file_path = Path(file_path)

    if not file_path.is_file():
        raise ExtractionError(
            f"Input file does not exist: {file_path}"
        )

    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise ExtractionError(
            f"Unsupported file format: {extension}"
        )

    logger.info("Extracting records from %s", file_path)

    try:
        if extension == ".csv":
            yield from extract_csv(file_path)

        elif extension == ".json":
            yield from extract_json(file_path)

    except (OSError, UnicodeError, csv.Error,
            json.JSONDecodeError) as error:

        logger.error("Extraction failed: %s", error)

        raise ExtractionError(
            f"Failed to extract data from {file_path}"
        ) from error


def extract_batches(
    file_path: str | Path,
    batch_size: int = 1000,
) -> Iterator[list[dict[str, Any]]]:
    """Group extracted records into manageable batches."""

    if batch_size < 1:
        raise ValueError("Batch size must be positive.")

    batch = []

    for record in extract_records(file_path):
        batch.append(record)

        if len(batch) >= batch_size:
            yield batch
            batch = []

    if batch:
        yield batch
