#!/usr/bin/env python3
"""Convert Nordnet transaction CSV to Musaffa portfolio import format."""

import argparse
import csv
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from mapping_cache import load_mapping
from models import NordnetCol, OutputRow, TRANSACTION_TYPE_MAP, TransactionType
from openfigi import resolve_isins


def parse_decimal(s: str) -> float:
    return float(s.replace(",", "."))


def reformat_date(date_str: str) -> str:
    """Convert YYYY-MM-DD to DD-MM-YYYY 00:00."""
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return dt.strftime("%d-%m-%Y 00:00")


def convert(input_path: Path, output_path: Path) -> None:
    load_dotenv()
    api_key = os.getenv("OPENFIGI_API_KEY")
    cache = load_mapping()

    raw_rows: list[tuple[TransactionType, list[str]]] = []
    with open(input_path, encoding="utf-16") as f:
        reader = csv.reader(f, delimiter="\t")
        next(reader)  # skip header
        for row in reader:
            try:
                tx_type = TransactionType(row[NordnetCol.TRANSACTION_TYPE])
            except ValueError:
                continue
            raw_rows.append((tx_type, row))

    isins = list({row[NordnetCol.ISIN] for _, row in raw_rows if row[NordnetCol.ISIN]})
    cache = resolve_isins(isins, cache, api_key)

    output_rows: list[OutputRow] = []
    skipped: list[str] = []
    for tx_type, row in raw_rows:
        isin = row[NordnetCol.ISIN]
        ticker_info = cache.get(isin)
        if not ticker_info:
            skipped.append(f"{row[NordnetCol.SECURITY_NAME]} (ISIN: {isin})")
            continue

        quantity = int(row[NordnetCol.QUANTITY])
        price = parse_decimal(row[NordnetCol.PRICE])

        output_rows.append(OutputRow(
            symbol=ticker_info["symbol"],
            units=quantity,
            order_value=round(price * quantity, 2),
            exchange_code=ticker_info["exchange_code"],
            type=TRANSACTION_TYPE_MAP[tx_type].value,
            type_code=ticker_info["type_code"],
            trade_date=reformat_date(row[NordnetCol.TRADE_DATE]),
        ))

    fieldnames = ["symbol", "units", "order_value", "exchange_code", "type", "type_code", "trade_date"]
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

    print(f"Written {len(output_rows)} transaction(s) to {output_path}")
    if skipped:
        print(f"Skipped {len(skipped)} row(s) (no ticker mapping):")
        for s in skipped:
            print(f"  - {s}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert Nordnet transaction CSV to Musaffa import format."
    )
    parser.add_argument("input", type=Path, help="Nordnet transactions-and-notes CSV file")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output CSV file (default: musaffa_import_<date>.csv)",
    )
    args = parser.parse_args()

    input_path: Path = args.input
    output_path: Path | None = args.output

    if not input_path.exists():
        print(f"Error: {input_path} not found", file=sys.stderr)
        sys.exit(1)

    output = output_path or Path(f"musaffa_import_{datetime.now().strftime('%Y-%m-%d')}.csv")
    convert(input_path, output)


if __name__ == "__main__":
    main()
