
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from src.models import Transaction


@dataclass
class ValidationResult:
    """Result of validating an incoming record."""

    is_valid: bool
    transaction: Transaction | None = None
    errors: list[dict[str, Any]] = field(default_factory=list)


def validate_record(record: dict[str, Any]) -> ValidationResult:
    """Validate a single transaction."""

    try:
        transaction = Transaction.model_validate(record)

        return ValidationResult(
            is_valid=True,
            transaction=transaction,
        )

    except ValidationError as error:
        errors = []

        for issue in error.errors():
            errors.append({
                "field": ".".join(
                    str(part) for part in issue["loc"]
                ),
                "message": issue["msg"],
                "type": issue["type"],
            })

        return ValidationResult(
            is_valid=False,
            errors=errors,
        )


def validate_batch(records):
    """Separate valid and invalid records."""

    valid_records = []
    invalid_records = []

    for record in records:
        result = validate_record(record)

        if result.is_valid:
            valid_records.append(result.transaction)

        else:
            invalid_records.append({
                "record": record,
                "errors": result.errors,
            })

    return valid_records, invalid_records
