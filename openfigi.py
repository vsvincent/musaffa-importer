from typing import Any, cast

import requests

from mapping_cache import save_mapping
from models import TickerInfo, TypeCode

OPENFIGI_URL = "https://api.openfigi.com/v3/mapping"
EXCHANGE_PRIORITY = ["GY", "NA", "LN"]


def infer_type_code(security_type: str, security_type2: str, name: str) -> TypeCode:
    combined = f"{security_type} {security_type2} {name}".upper()
    if any(kw in combined for kw in ("ETF", "ETC", "ETP")):
        return TypeCode.ETF
    if any(kw in combined for kw in ("EQUITY", "COMMON STOCK")):
        return TypeCode.COMMON_STOCK
    return TypeCode.OTHER


def pick_best_result(results: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not results:
        return None
    eur_results = [r for r in results if r.get("currency") == "EUR"]
    candidates = eur_results if eur_results else results
    for exch in EXCHANGE_PRIORITY:
        for r in candidates:
            if r.get("exchCode") == exch:
                return r
    return candidates[0]


def lookup_isins(isins: list[str], api_key: str | None) -> dict[str, TickerInfo | None]:
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if api_key:
        headers["X-OPENFIGI-APIKEY"] = api_key

    payload = [{"idType": "ID_ISIN", "idValue": isin} for isin in isins]
    response = requests.post(OPENFIGI_URL, json=payload, headers=headers, timeout=30)
    response.raise_for_status()

    api_results = cast(list[dict[str, Any]], response.json())
    mapping: dict[str, TickerInfo | None] = {}
    for isin, result in zip(isins, api_results):
        data = cast(list[dict[str, Any]], result.get("data", []))
        best = pick_best_result(data)
        if best:
            mapping[isin] = TickerInfo(
                symbol=str(best.get("ticker", "")),
                exchange_code=str(best.get("exchCode", "")),
                type_code=infer_type_code(
                    str(best.get("securityType", "")),
                    str(best.get("securityType2", "")),
                    str(best.get("name", "")),
                ).value,
            )
        else:
            mapping[isin] = None
    return mapping


def resolve_isins(
    isins: list[str],
    cache: dict[str, TickerInfo | None],
    api_key: str | None,
) -> dict[str, TickerInfo | None]:
    missing = [isin for isin in isins if isin and isin not in cache]
    if not missing:
        return cache

    print(f"Looking up {len(missing)} ISIN(s) via OpenFIGI...")
    for i in range(0, len(missing), 100):
        chunk = missing[i : i + 100]
        cache.update(lookup_isins(chunk, api_key))

    save_mapping(cache)
    return cache
