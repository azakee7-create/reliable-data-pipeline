
import argparse
import csv
import json
import random
from pathlib import Path

from faker import Faker


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = BASE_DIR / "data" / "raw"

CATEGORIES = [
    "Electronics",
    "Clothing",
    "Home and Kitchen",
    "Books",
    "Beauty",
    "Sports",
    "Groceries",
    "Office Supplies",
]

STATUSES = ["completed", "pending", "cancelled"]

FIELDS = [
    "transaction_id",
    "customer_id",
    "product_id",
    "category",
    "quantity",
    "unit_price",
    "currency",
    "timestamp",
    "status",
]


def generate_transaction(index, rng, fake):
    """Generate a valid retail transaction."""

    return {
        "transaction_id": f"TXN-{index:08d}",
        "customer_id": f"CUST-{rng.randint(1, 5000):05d}",
        "product_id": f"PROD-{rng.randint(1, 1000):05d}",
        "category": rng.choice(CATEGORIES),
        "quantity": rng.randint(1, 20),
        "unit_price": round(rng.uniform(1.00, 1500.00), 2),
        "currency": "USD",
        "timestamp": fake.date_time_between(
            start_date="-1y",
            end_date="now",
        ).isoformat(),
        "status": rng.choice(STATUSES),
    }


def inject_error(transaction, error_type, records, rng):
    """Introduce a controlled data quality problem."""

    record = transaction.copy()

    if error_type == "duplicate":
        if records:
            return rng.choice(records).copy()

    elif error_type == "missing_value":
        field = rng.choice([
            "customer_id",
            "product_id",
            "unit_price",
            "quantity",
        ])
        record[field] = None

    elif error_type == "invalid_price":
        record["unit_price"] = -abs(record["unit_price"])

    elif error_type == "invalid_quantity":
        record["quantity"] = rng.randint(-20, 0)

    elif error_type == "invalid_timestamp":
        record["timestamp"] = "invalid-date"

    return record


def generate_dataset(count, error_rate, seed):
    """Generate a dataset containing valid and invalid records."""

    rng = random.Random(seed)
    fake = Faker()
    fake.seed_instance(seed)

    records = []
    statistics = {
        "valid": 0,
        "duplicate": 0,
        "missing_value": 0,
        "invalid_price": 0,
        "invalid_quantity": 0,
        "invalid_timestamp": 0,
    }

    error_types = [
        "duplicate",
        "missing_value",
        "invalid_price",
        "invalid_quantity",
        "invalid_timestamp",
    ]

    error_weights = [3, 2, 2, 2, 1]

    for index in range(1, count + 1):
        transaction = generate_transaction(index, rng, fake)

        if index > 1 and rng.random() < error_rate:
            error_type = rng.choices(
                error_types,
                weights=error_weights,
                k=1,
            )[0]

            transaction = inject_error(
                transaction,
                error_type,
                records,
                rng,
            )

            statistics[error_type] += 1

        else:
            statistics["valid"] += 1

        records.append(transaction)

    return records, statistics


def save_csv(records, output_path):
    """Write transaction records to a CSV file."""

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)


def save_json(records, output_path):
    """Write transaction records to a JSON file."""

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(records, file, indent=2)


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic retail transaction data."
    )

    parser.add_argument(
        "--count",
        type=int,
        default=10000,
        help="Number of transactions to generate.",
    )

    parser.add_argument(
        "--error-rate",
        type=float,
        default=0.10,
        help="Probability of introducing a data error.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for repeatable generation.",
    )

    parser.add_argument(
        "--format",
        choices=["csv", "json", "both"],
        default="both",
        help="Output file format.",
    )

    args = parser.parse_args()

    if args.count < 1:
        parser.error("Transaction count must be positive.")

    if not 0 <= args.error_rate <= 1:
        parser.error("Error rate must be between 0 and 1.")

    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

    records, statistics = generate_dataset(
        args.count,
        args.error_rate,
        args.seed,
    )

    if args.format in ["csv", "both"]:
        csv_path = RAW_DATA_DIR / "transactions.csv"
        save_csv(records, csv_path)
        print(f"CSV saved: {csv_path}")

    if args.format in ["json", "both"]:
        json_path = RAW_DATA_DIR / "transactions.json"
        save_json(records, json_path)
        print(f"JSON saved: {json_path}")

    print("\nDATA GENERATION REPORT")
    print("-" * 40)
    print(f"Total records: {args.count:,}")

    for category, total in statistics.items():
        percentage = total / args.count * 100
        print(f"{category:<22} {total:>8,} ({percentage:.2f}%)")

    print("-" * 40)
    print("Dataset generation completed successfully.")


if __name__ == "__main__":
    main()
