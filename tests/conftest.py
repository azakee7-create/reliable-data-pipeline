import pytest


@pytest.fixture
def valid_record():
    return {
        "transaction_id": "TXN-00000001",
        "customer_id": "CUST-00001",
        "product_id": "PROD-00001",
        "category": "Electronics",
        "quantity": 3,
        "unit_price": "49.99",
        "currency": "USD",
        "timestamp": "2026-01-15T12:00:00",
        "status": "completed",
    }
