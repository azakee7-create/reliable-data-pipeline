# System Architecture

## Overview

The Reliable Retail Data Pipeline implements a modular extract,
transform, and load architecture with explicit validation,
transactional persistence, and operational observability.

## Component Responsibilities

| Component | Responsibility |
|---|---|
| config.py | Centralized configuration and directory management |
| extract.py | Input parsing and batch generation |
| models.py | Transaction schema and field constraints |
| validate.py | Record validation and error classification |
| transform.py | Data normalization and monetary conversion |
| load.py | Database initialization, insertion, and retries |
| logging_config.py | Structured execution logging |
| pipeline.py | Workflow orchestration and execution reporting |

## Processing Sequence

```mermaid
sequenceDiagram
    participant Input
    participant Extractor
    participant Validator
    participant Transformer
    participant Loader
    participant Database
    participant Quarantine

    Input->>Extractor: Read transaction records

    loop Each processing batch
        Extractor->>Validator: Raw records
        Validator->>Quarantine: Invalid records and errors
        Validator->>Transformer: Valid transactions
        Transformer->>Loader: Normalized transactions
        Loader->>Database: Begin batch transaction

        alt Successful insertion
            Database-->>Loader: Commit transaction
        else Retryable failure
            Database-->>Loader: Operational error
            Loader->>Loader: Exponential backoff
            Loader->>Database: Retry transaction
        else Permanent failure
            Database-->>Loader: Error and rollback
            Loader-->>Extractor: Terminate execution
        end
    end
```

## Data Model

The transactions table uses transaction_id as its primary key.

Stored attributes include:

- Transaction identifier.
- Customer identifier.
- Product identifier.
- Product category.
- Quantity.
- Unit price in integer cents.
- Total transaction amount in integer cents.
- Currency.
- Normalized UTC timestamp.
- Transaction status.
- Database insertion timestamp.

Indexes support customer, timestamp, and category queries.

## Transactional Integrity

Each batch is inserted within a database transaction.

If an insertion fails, the transaction is rolled back. Previously
committed batches remain persisted.

This limits the scope of an individual batch failure without
discarding successful earlier work.

## Idempotency

The database enforces transaction identifier uniqueness.

Insertions use ON CONFLICT DO NOTHING for existing identifiers.

Reprocessing an identical dataset does not create additional
database rows.

The current conflict policy preserves the first stored transaction
rather than updating it with subsequent conflicting records.

Idempotency applies to database insertion. Execution logs,
quarantine files, and reports are generated separately for each run.

## Retry Strategy

Retryable SQLite operational failures include busy and locked
database conditions.

The default retry policy permits three retries after the initial
attempt, with exponential backoff.

| Attempt | Delay before attempt |
|---:|---:|
| Initial | None |
| Retry 1 | 1 second |
| Retry 2 | 2 seconds |
| Retry 3 | 4 seconds |

SQLite connection timeouts may add additional waiting time.

Permanent failures terminate the execution rather than being
retried indefinitely.

## Recovery Model

```mermaid
flowchart TD
    A[Start Execution] --> B[Commit Batch 1]
    B --> C[Commit Batch 2]
    C --> D[Failure During Batch 3]
    D --> E[Failed Execution Report]
    E --> F[Restart Pipeline]
    F --> G[Skip Existing Transaction IDs]
    G --> H[Insert Remaining Transactions]
    H --> I[Completed Execution Report]
```

Recovery relies on transaction atomicity and database idempotency.

The pipeline rereads the input from the beginning rather than
resuming from a persisted checkpoint.

## Memory Management

CSV extraction yields individual records and groups them into
configurable batches.

Validation and transformation operate on the current batch rather
than retaining the entire CSV dataset.

JSON input and synthetic dataset generation are currently
memory-resident.

## Observability

Each execution receives a unique run identifier.

Operational outputs include:

- Structured JSONL logs.
- Rejected records with validation errors.
- Machine-readable execution reports.
- Duration and throughput measurements.
- Inserted, rejected, duplicate, and retry counts.

Completed execution reports support reconciliation of incoming
records against their final disposition.

Failed execution reports may not contain a complete database
count; persisted database state can be inspected independently.

## Security Considerations

- Parameterized SQL statements.
- Explicit schema validation.
- Non-root Docker execution by default.
- Read-only repository permissions for GitHub Actions.
- Synthetic data rather than sensitive customer information.
- Generated runtime data excluded from version control.

Production deployment would additionally require appropriate
authentication, authorization, encryption, secrets management,
and data retention controls.
