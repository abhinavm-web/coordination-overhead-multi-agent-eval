from __future__ import annotations

import csv
import hashlib
from pathlib import Path


SAMPLE_FILES: dict[str, str] = {
    "sales_q1.csv": """day,revenue_usd,orders
1,1200,12
2,1425,15
3,980,9
4,1750,17
5,1600,16
""",
    "inventory.csv": """sku,item,stock,reorder_level
A1,laptop,7,5
B2,monitor,3,6
C3,keyboard,18,10
D4,router,4,8
""",
}


def arguments_hash(filename: str) -> str:
    return "sha256:" + hashlib.sha256(filename.encode("utf-8")).hexdigest()


def read_file(filename: str) -> str:
    if filename not in SAMPLE_FILES:
        raise ValueError(f"Unknown sample file: {filename}")
    return SAMPLE_FILES[filename]


def sum_csv_column(filename: str, column: str) -> float:
    content = read_file(filename)
    rows = csv.DictReader(content.splitlines())
    return sum(float(row[column]) for row in rows)


def count_csv_rows(filename: str) -> int:
    content = read_file(filename)
    return sum(1 for _ in csv.DictReader(content.splitlines()))

