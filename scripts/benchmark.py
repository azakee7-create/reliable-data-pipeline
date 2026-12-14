import argparse
import csv
import json
import platform
import sys
import tempfile
import time
import tracemalloc

from datetime import datetime, timezone
from pathlib import Path

from scripts.generate_data import (
    generate_dataset,
    save_csv,
)
from src.pipeline import run_pipeline


BASE_DIR = Path(__file__).resolve().parents[1]
BENCHMARK_DIR = BASE_DIR / "benchmarks"


def benchmark_pipeline(
    input_path,
    record_count,
    batch_size,
    workspace,
    measure_memory=False,
):
    """Measure pipeline performance using a fresh database."""

    run_dir = workspace / (
        f"records_{record_count}_batch_{batch_size}"
    )

    run_dir.mkdir(parents=True, exist_ok=True)

    database_path = run_dir / "benchmark.db"

    if measure_memory:
        tracemalloc.start()

    start = time.perf_counter()

    try:
        report = run_pipeline(
            input_file=input_path,
            database_path=database_path,
            batch_size=batch_size,
            quarantine_dir=run_dir / "quarantine",
            report_dir=run_dir / "reports",
        )

        elapsed = time.perf_counter() - start

        peak_memory = None

        if measure_memory:
            _, peak = tracemalloc.get_traced_memory()
            peak_memory = round(
                peak / (1024 ** 2),
                2,
            )

    finally:
        if measure_memory:
            tracemalloc.stop()

    if report.status != "completed":
        raise RuntimeError(report.error)

    if report.records_read != record_count:
        raise RuntimeError("Unexpected record count.")

    if report.records_read != (
        report.inserted_records
        + report.duplicate_records
        + report.rejected_records
    ):
        raise RuntimeError("Record accounting mismatch.")

    if report.database_total != report.inserted_records:
        raise RuntimeError("Database count mismatch.")

    database_size = sum(
        path.stat().st_size
        for path in run_dir.glob("benchmark.db*")
        if path.is_file()
    )

    return {
        "records": record_count,
        "batch_size": batch_size,
        "duration_seconds": round(elapsed, 4),
        "records_per_second": round(
            report.records_read / elapsed,
            2,
        ),
        "peak_python_memory_mb": peak_memory,
        "database_size_mb": round(
            database_size / (1024 ** 2),
            2,
        ),
        "inserted": report.inserted_records,
        "rejected": report.rejected_records,
        "duplicates": report.duplicate_records,
        "batches": report.batches_processed,
        "retries": report.retries,
        "status": report.status,
    }


def save_results(results, measure_memory):
    """Save benchmark measurements and environment details."""

    BENCHMARK_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    metadata = {
        "timestamp": timestamp,
        "python_version": sys.version,
        "platform": platform.platform(),
        "processor": platform.processor(),
        "memory_tracing_enabled": measure_memory,
        "results": results,
    }

    json_path = BENCHMARK_DIR / (
        f"benchmark_{timestamp}.json"
    )

    csv_path = BENCHMARK_DIR / (
        f"benchmark_{timestamp}.csv"
    )

    json_path.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys(),
        )

        writer.writeheader()
        writer.writerows(results)

    return json_path, csv_path


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark retail data pipeline."
    )

    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=[10000, 100000, 1000000],
    )

    parser.add_argument(
        "--batch-sizes",
        nargs="+",
        type=int,
        default=[1000],
    )

    parser.add_argument(
        "--measure-memory",
        action="store_true",
    )

    args = parser.parse_args()

    if any(size < 1 for size in args.sizes):
        parser.error("Dataset sizes must be positive.")

    if any(size < 1 for size in args.batch_sizes):
        parser.error("Batch sizes must be positive.")

    results = []

    with tempfile.TemporaryDirectory() as temp_dir:

        workspace = Path(temp_dir)

        for count in dict.fromkeys(args.sizes):

            print(
                f"\nGenerating {count:,} records...",
                flush=True,
            )

            records, _ = generate_dataset(
                count=count,
                error_rate=0.10,
                seed=42,
            )

            input_path = workspace / (
                f"transactions_{count}.csv"
            )

            save_csv(records, input_path)

            del records

            for batch_size in dict.fromkeys(
                args.batch_sizes
            ):

                print(
                    f"\nBenchmarking {count:,} records "
                    f"with batch size {batch_size:,}",
                    flush=True,
                )

                result = benchmark_pipeline(
                    input_path=input_path,
                    record_count=count,
                    batch_size=batch_size,
                    workspace=workspace,
                    measure_memory=args.measure_memory,
                )

                results.append(result)

    json_path, csv_path = save_results(
        results,
        args.measure_memory,
    )

    print("\nBENCHMARK RESULTS")
    print("=" * 75)

    for result in results:
        print(
            f"Records: {result['records']:>10,} | "
            f"Batch: {result['batch_size']:>6,} | "
            f"Time: {result['duration_seconds']:>8.4f}s | "
            f"Rate: {result['records_per_second']:>12,.2f}/s"
        )

        print(
            f"Peak Python memory: "
            f"{result['peak_python_memory_mb']} MB | "
            f"Database: {result['database_size_mb']} MB"
        )

    print("=" * 75)
    print(f"JSON results: {json_path}")
    print(f"CSV results: {csv_path}")


if __name__ == "__main__":
    main()
