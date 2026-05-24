from __future__ import annotations

import hashlib


STATIC_TABLES: dict[str, dict[str, object]] = {
    "countries": {
        "France": "Paris",
        "Japan": "Tokyo",
        "Brazil": "Brasilia",
        "Kenya": "Nairobi",
        "Canada": "Ottawa",
        "India": "New Delhi",
        "Australia": "Canberra",
        "Norway": "Oslo",
        "Mexico": "Mexico City",
        "Egypt": "Cairo",
    },
    "currency_rates": {
        "USD_to_EUR": 0.92,
        "USD_to_GBP": 0.79,
        "USD_to_JPY": 155.4,
        "EUR_to_USD": 1.09,
    },
    "products": {
        "laptop": 1299.0,
        "monitor": 279.0,
        "keyboard": 89.0,
        "tablet": 599.0,
        "router": 149.0,
    },
}


def arguments_hash(table: str, key: str) -> str:
    raw = f"{table}:{key}"
    return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


def lookup(table: str, key: str) -> object:
    if table not in STATIC_TABLES:
        raise ValueError(f"Unknown lookup table: {table}")
    if key not in STATIC_TABLES[table]:
        raise ValueError(f"Unknown key {key!r} for table {table!r}")
    return STATIC_TABLES[table][key]

