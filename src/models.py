
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.config import VALID_CURRENCIES, VALID_STATUSES


class Transaction(BaseModel):
    """Validated retail transaction schema."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    transaction_id: str = Field(min_length=1, max_length=50)
    customer_id: str = Field(min_length=1, max_length=50)
    product_id: str = Field(min_length=1, max_length=50)
    category: str = Field(min_length=1, max_length=100)

    quantity: int = Field(gt=0, le=100000)

    unit_price: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
        allow_inf_nan=False,
    )

    currency: str
    timestamp: datetime
    status: str

    @field_validator(
        "transaction_id",
        "customer_id",
        "product_id",
        "currency",
        mode="before",
    )
    @classmethod
    def normalize_uppercase(cls, value):
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("status", mode="before")
    @classmethod
    def normalize_status(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value):
        if value not in VALID_CURRENCIES:
            raise ValueError("Unsupported currency.")
        return value

    @field_validator("status")
    @classmethod
    def validate_status(cls, value):
        if value not in VALID_STATUSES:
            raise ValueError("Unsupported transaction status.")
        return value

    @field_validator("quantity", mode="before")
    @classmethod
    def reject_boolean_quantity(cls, value):
        if isinstance(value, bool):
            raise ValueError("Quantity must be an integer.")
        return value

    @field_validator("timestamp", mode="before")
    @classmethod
    def validate_timestamp_format(cls, value):
        if isinstance(value, datetime):
            return value

        if not isinstance(value, str):
            raise ValueError("Timestamp must be an ISO datetime.")

        return datetime.fromisoformat(value.strip())
