# Reliable Retail Data Pipeline

A fault-aware, batch-oriented ETL pipeline for processing synthetic retail
transactions with schema validation, data normalization, transactional
storage, duplicate prevention, automated recovery mechanisms, and
structured observability.

## Engineering Highlights

- Processed 1,000,000 synthetic transactions in 194.68 seconds.
- Achieved approximately 5,137 records per second at a batch size of 1,000
  during the million-record benchmark.
- Improved throughput by 6.96x through batch-size optimization.
- Achieved 25,985 records per second on a 100,000-record workload.
- Passed 37 automated tests with 92.22% source statement coverage.
- Verified execution in native Windows and containerized Linux environments.
- Implemented transactional rollback, exponential backoff, duplicate
  prevention, and safe reprocessing after interrupted execution.

## Architecture

```mermaid
flowchart TD
    A[CSV or JSON Input] --> B[Extraction Engine]
    B --> C[Batch Processing]
    C --> D[Schema Validation]
    D -->|Invalid| E[Quarantine JSONL]
    D -->|Valid| F[Data Transformation]
    F --> G[Transactional Database Loader]
    G --> H[(SQLite Database)]
    G -->|Transient Failure| I[Exponential Backoff]
    I --> G
    G -->|Permanent Failure| J[Failed Execution Report]
    H --> K[Execution Report]
    B -.-> L[Structured Logging]
    D -.-> L
    G -.-> L
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.14 | Application implementation |
| SQLite | Transactional data storage |
| Pydantic | Schema validation |
| Faker | Synthetic dataset generation |
| Pytest | Automated testing and fault injection |
| pytest-cov | Statement coverage measurement |
| Docker | Containerized execution |
| Docker Compose | Reproducible service configuration |
| GitHub Actions | Continuous integration and scheduled execution |

## Core Features

### Data ingestion

- CSV and JSON input support.
- Streaming CSV extraction.
- Configurable processing batch sizes.
- Explicit extraction error handling.

### Data quality

- Schema-based validation.
- Required field and data type enforcement.
- Currency and transaction status validation.
- Positive quantity and monetary value enforcement.
- UTC timestamp normalization.
- Integer-cent monetary calculations.
- Invalid record quarantine with validation error details.

### Reliability

- Database-enforced transaction ID uniqueness.
- Idempotent database insertion.
- Atomic batch transactions.
- Automatic rollback on failed batch insertion.
- Exponential backoff for retryable SQLite errors.
- Bounded retry attempts.
- Safe reruns following partial execution failure.

### Observability

- Structured JSONL execution logs.
- Unique execution identifiers.
- Machine-readable execution reports.
- Record-level rejection details.
- Throughput and execution duration measurements.
- Duplicate, rejection, insertion, and retry counters.

## Performance Benchmarks

Benchmarks were executed locally on Windows using Python 3.14.8
and synthetic CSV datasets with a 10% error injection rate.

### Workload scaling

Batch size: 1,000. Memory tracing disabled.

| Input records | Duration | Records/sec | Database footprint |
|---:|---:|---:|---:|
| 10,000 | 0.4356 s | 22,954.32 | 1.93 MiB |
| 100,000 | 8.8841 s | 11,256.03 | 19.48 MiB |
| 1,000,000 | 194.6812 s | 5,136.60 | 195.77 MiB |

### Batch-size optimization

Dataset: 100,000 transactions.

| Batch size | Duration | Records/sec |
|---:|---:|---:|
| 100 | 26.7679 s | 3,735.81 |
| 1,000 | 8.7359 s | 11,447.05 |
| 5,000 | 4.6013 s | 21,733.16 |
| 10,000 | 3.8484 s | 25,984.81 |

Increasing batch size from 100 to 10,000 improved measured throughput
by approximately 6.96x and reduced execution time by 85.6%.

### Memory efficiency

Batch size: 1,000. Python memory tracing enabled.

| Input records | Peak traced Python memory |
|---:|---:|
| 10,000 | 4.57 MiB |
| 100,000 | 6.57 MiB |

A tenfold increase in input size increased peak traced Python memory
by approximately 43.8%.

### Million-record reconciliation

| Record disposition | Count |
|---|---:|
| Total input records | 1,000,000 |
| Successfully inserted | 899,747 |
| Invalid records rejected | 72,337 |
| Duplicate records prevented | 27,916 |
| Unaccounted records | 0 |

Raw benchmark measurements and environment metadata are available
in the `benchmarks/` directory.

## Automated Testing

| Environment | Tests passed | Statement coverage |
|---|---:|---:|
| Windows / Python 3.14.8 | 37/37 | 92.22% |
| Docker Linux / Python 3.14.11 | 37/37 | 92.22% |

The test suite verifies:

- Schema validation and normalization.
- Monetary calculations.
- CSV and JSON extraction.
- Database initialization and insertion.
- Duplicate prevention and idempotency.
- Atomic transaction rollback.
- Simulated transient database failure recovery.
- Retry exhaustion and permanent failure handling.
- End-to-end pipeline execution.
- Recovery following simulated interruption.

## Getting Started

### Clone the repository

```bash
git clone https://github.com/azakee7-create/reliable-data-pipeline.git
cd reliable-data-pipeline
```

### Install dependencies

Requires Python 3.14.

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source .venv/bin/activate
```

```bash
python -m pip install -r requirements.txt
```

### Generate synthetic transactions

```bash
python -m scripts.generate_data --count 10000 --error-rate 0.10 --seed 42 --format csv
```

### Execute the pipeline

```bash
python -m src.pipeline --input data/raw/transactions.csv --batch-size 1000
```

### Run automated tests

```bash
python -m pytest tests -v --cov=src --cov-report=term-missing --cov-fail-under=90
```

### Run performance benchmarks

```bash
python -m scripts.benchmark --sizes 10000 100000 1000000 --batch-sizes 1000
```

Compare batch sizes:

```bash
python -m scripts.benchmark --sizes 100000 --batch-sizes 100 1000 5000 10000
```

Measure traced Python memory:

```bash
python -m scripts.benchmark --sizes 10000 100000 --batch-sizes 1000 --measure-memory
```

## Docker Execution

Generate the input dataset using the instructions above, then run:

```bash
docker compose build
docker compose run --rm tests
docker compose run --rm pipeline
```

The container runs as a non-root user by default.
Mounted directories preserve databases, logs, and execution reports.

Linux hosts may require appropriate bind-mount directory permissions.

## Continuous Integration

The repository includes GitHub Actions workflows configured to:

- Execute automated tests on pushes and pull requests to main.
- Enforce a minimum statement coverage threshold of 90%.
- Build and test the Docker image.
- Execute a containerized integration workload.
- Retain execution and coverage reports as workflow artifacts.
- Execute a scheduled synthetic workload every Monday at 06:00 UTC.

## Repository Structure

```text
reliable-data-pipeline/
|-- .github/workflows/
|   |-- ci.yml
|   `-- scheduled-pipeline.yml
|-- benchmarks/
|-- docs/
|   `-- architecture.md
|-- scripts/
|   |-- generate_data.py
|   `-- benchmark.py
|-- src/
|   |-- config.py
|   |-- extract.py
|   |-- models.py
|   |-- validate.py
|   |-- transform.py
|   |-- load.py
|   |-- logging_config.py
|   `-- pipeline.py
|-- tests/
|-- Dockerfile
|-- compose.yaml
|-- requirements.txt
|-- DEVELOPMENT.md
`-- README.md
```

Runtime data and log directories are created as needed.

## Current Limitations

- SQLite provides local transactional storage rather than distributed
  database infrastructure.
- JSON extraction loads the complete input document into memory.
- Synthetic dataset generation is currently memory-resident.
- Recovery uses safe reprocessing rather than persisted checkpoints.
- Duplicate handling uses a first-record-wins policy.
- Benchmark results are single-run local measurements, not production
  service-level guarantees.
- Memory tracing excludes dataset generation and does not measure total
  process or operating-system memory.
- Fault injection simulates database failures and interrupted execution;
  it does not replace multi-process contention or crash testing.
- Scheduled executions use fresh datasets and ephemeral databases.

## Additional Documentation

- [System Architecture](docs/architecture.md)
- [Development Notes](DEVELOPMENT.md)

## License

MIT License.
