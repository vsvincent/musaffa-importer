from enum import Enum
from typing import TypedDict


class NordnetCol(int, Enum):
    TRADE_DATE = 2
    TRANSACTION_TYPE = 5
    SECURITY_NAME = 6
    ISIN = 7
    QUANTITY = 8
    PRICE = 9


class TransactionType(str, Enum):
    BOUGHT = "KÖPT"
    SOLD = "SÅLT"


class MusaffaType(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class TypeCode(str, Enum):
    ETF = "etf"
    COMMON_STOCK = "common_stock"
    OTHER = "other"


class TickerInfo(TypedDict):
    symbol: str
    exchange_code: str
    type_code: str


class OutputRow(TypedDict):
    symbol: str
    units: int
    order_value: float
    exchange_code: str
    type: str
    type_code: str
    trade_date: str


TRANSACTION_TYPE_MAP: dict[TransactionType, MusaffaType] = {
    TransactionType.BOUGHT: MusaffaType.BUY,
    TransactionType.SOLD: MusaffaType.SELL,
}
