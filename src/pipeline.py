import argparse
import json
import logging
import time
import uuid

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from src.config import (
    BATCH_SIZE,
    DATABASE_PATH,
    PROCESSED_DATA_DIR,
    QUARANTINE_DIR,
    initialize_directories,
)
from src.extract import extract_batches
from src.validate import validate_batch
from src.transform import transform_batch
from src.load import (
    initialize_database,
    load_batch,
    get_transaction_count,
)
from src.logging_config import configure_logging


logger = logging.getLogger(__name__)


@dataclass
class PipelineReport:
    """Execution statistics for a pipeline run."""

    run_id: str
    input_file: str
    database_path: str
    started_at: str
    status: str = "running"
    records_read: int = 0
    valid_records: int = 0
    rejected_records: int = 0
    inserted_records: int = 0
    duplicate_records: int = 0
    batches_processed: int = 0
    retries: int = 0
    database_total: int = 0
    duration_seconds: float = 0.0
    records_per_second: float = 0.0
    finished_at: str = ""
    error: str | None = None


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def write_report(report, output_dir):
    """Persist execution statistics as JSON."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    report_path = (
        output_dir / f"report_{report.run_id}.json"
    )

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(asdict(report), file, indent=2)

    return report_path


def run_pipeline(
    input_file,
    database_path=DATABASE_PATH,
    batch_size=BATCH_SIZE,
    quarantine_dir=QUARANTINE_DIR,
    report_dir=PROCESSED_DATA_DIR,
):
    """Execute the complete retail data pipeline."""

    if batch_size < 1:
        raise ValueError("Batch size must be positive.")

    initialize_directories()

    run_id = uuid.uuid4().hex

    configure_logging(run_id)

    quarantine_dir = Path(quarantine_dir)
    quarantine_dir.mkdir(parents=True, exist_ok=True)

    quarantine_path = (
        quarantine_dir / f"rejected_{run_id}.jsonl"
    )

    report = PipelineReport(
        run_id=run_id,
        input_file=str(input_file),
        database_path=str(database_path),
        started_at=utc_now(),
    )

    start_time = time.perf_counter()

    logger.info("Pipeline started: %s", run_id)

    try:
        initialize_database(database_path)

        with quarantine_path.open(
            "w",
            encoding="utf-8",
        ) as quarantine_file:

            for batch in extract_batches(
                input_file,
                batch_size,
            ):
                report.records_read += len(batch)

                valid, invalid = validate_batch(batch)

                report.valid_records += len(valid)
                report.rejected_records += len(invalid)

                for rejected in invalid:
                    quarantine_file.write(
                        json.dumps(
                            rejected,
                            default=str,
                        ) + "\n"
                    )

                quarantine_file.flush()

                transformed = transform_batch(valid)

                result = load_batch(
                    transformed,
                    database_path=database_path,
                )

                report.inserted_records += result.inserted
                report.duplicate_records += result.duplicates
                report.retries += result.retries
                report.batches_processed += 1

                logger.info(
                    "Batch %s completed: read=%s "
                    "rejected=%s inserted=%s duplicates=%s",
                    report.batches_processed,
                    len(batch),
                    len(invalid),
                    result.inserted,
                    result.duplicates,
                )

        report.database_total = get_transaction_count(
            database_path
        )

        report.status = "completed"

    except Exception as error:
        report.status = "failed"
        report.error = str(error)

        logger.exception("Pipeline execution failed.")

    finally:
        report.finished_at = utc_now()

        elapsed = time.perf_counter() - start_time

        report.duration_seconds = round(elapsed, 6)

        if elapsed > 0:
            report.records_per_second = round(
                report.records_read / elapsed,
                2,
            )

        report_path = write_report(
            report,
            report_dir,
        )

        logger.info(
            "Execution report saved: %s",
            report_path,
        )

        logger.info(
            "Pipeline finished with status: %s",
            report.status,
        )

    return report


def print_report(report):
    """Display a readable execution summary."""

    print("\nPIPELINE EXECUTION REPORT")
    print("=" * 50)

    for key, value in asdict(report).items():
        label = key.replace("_", " ").title()
        print(f"{label:<25} {value}")

    print("=" * 50)


def main():
    parser = argparse.ArgumentParser(
        description="Reliable retail data pipeline."
    )

    parser.add_argument(
        "--input",
        required=True,
        help="Path to an incoming CSV or JSON file.",
    )

    parser.add_argument(
        "--database",
        default=str(DATABASE_PATH),
        help="Path to the SQLite database.",
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=BATCH_SIZE,
        help="Number of records per processing batch.",
    )

    args = parser.parse_args()

    if args.batch_size < 1:
        parser.error("Batch size must be positive.")

    report = run_pipeline(
        input_file=args.input,
        database_path=args.database,
        batch_size=args.batch_size,
    )

    print_report(report)

    return 0 if report.status == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
