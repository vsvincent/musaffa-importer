import json
from pathlib import Path
from typing import cast

from models import TickerInfo

MAPPING_FILE = Path("ticker_mapping.json")


def load_mapping() -> dict[str, TickerInfo | None]:
    if MAPPING_FILE.exists():
        with open(MAPPING_FILE, encoding="utf-8") as f:
            return cast(dict[str, TickerInfo | None], json.load(f))
    return {}


def save_mapping(mapping: dict[str, TickerInfo | None]) -> None:
    with open(MAPPING_FILE, "w", encoding="utf-8") as f:
        json.dump(mapping, f, indent=2, ensure_ascii=False)
