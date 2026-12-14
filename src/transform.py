
from datetime import timezone
from typing import Any

from src.models import Transaction


def normalize_timestamp(timestamp):
    """Convert timestamps to standardized UTC format."""

    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)

    return timestamp.astimezone(timezone.utc).isoformat()


def transform_record(
    transaction: Transaction,
) -> dict[str, Any]:
    """Convert a validated transaction into database format."""

    unit_price_cents = int(transaction.unit_price * 100)

    total_amount_cents = (
        transaction.quantity * unit_price_cents
    )

    return {
        "transaction_id": transaction.transaction_id,
        "customer_id": transaction.customer_id,
        "product_id": transaction.product_id,
        "category": transaction.category.title(),
        "quantity": transaction.quantity,
        "unit_price_cents": unit_price_cents,
        "total_amount_cents": total_amount_cents,
        "currency": transaction.currency,
        "timestamp": normalize_timestamp(
            transaction.timestamp
        ),
        "status": transaction.status,
    }


def transform_batch(transactions):
    """Transform a batch of validated transactions."""

    return [
        transform_record(transaction)
        for transaction in transactions
    ]
