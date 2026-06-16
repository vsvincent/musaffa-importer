import pytest

from convert_nordnet import parse_decimal, reformat_date
from models import TypeCode
from openfigi import infer_type_code, pick_best_result


class TestParseDecimal:
    def test_comma_decimal(self):
        assert parse_decimal("1,5") == 1.5

    def test_no_comma(self):
        assert parse_decimal("100") == 100.0

    def test_large_value(self):
        assert parse_decimal("1234,56") == pytest.approx(1234.56)

    def test_zero(self):
        assert parse_decimal("0,00") == 0.0


class TestReformatDate:
    def test_basic(self):
        assert reformat_date("2024-03-15") == "15-03-2024 00:00"

    def test_zero_padded(self):
        assert reformat_date("2023-01-01") == "01-01-2023 00:00"

    def test_end_of_year(self):
        assert reformat_date("2023-12-31") == "31-12-2023 00:00"

    def test_invalid_format_raises(self):
        with pytest.raises(ValueError):
            reformat_date("15-03-2024")


class TestInferTypeCode:
    def test_etf_keyword(self):
        assert infer_type_code("ETF", "", "") == TypeCode.ETF

    def test_etc_keyword(self):
        assert infer_type_code("", "ETC", "") == TypeCode.ETF

    def test_etp_in_name(self):
        assert infer_type_code("", "", "iShares ETP USD") == TypeCode.ETF

    def test_equity(self):
        assert infer_type_code("Common Stock", "Equity", "") == TypeCode.COMMON_STOCK

    def test_common_stock_phrase(self):
        assert infer_type_code("Common Stock", "", "") == TypeCode.COMMON_STOCK

    def test_other(self):
        assert infer_type_code("Bond", "Fixed Income", "Some Bond Fund") == TypeCode.OTHER

    def test_etf_takes_priority_over_equity(self):
        # ETF check runs first
        assert infer_type_code("ETF", "Equity", "") == TypeCode.ETF

    def test_case_insensitive(self):
        assert infer_type_code("etf", "", "") == TypeCode.ETF


class TestPickBestResult:
    def test_empty_returns_none(self):
        assert pick_best_result([]) is None

    def test_single_result_returned(self):
        r = {"ticker": "AAPL", "exchCode": "US", "currency": "USD"}
        assert pick_best_result([r]) == r

    def test_prefers_eur_currency(self):
        usd = {"ticker": "AAPL", "exchCode": "US", "currency": "USD"}
        eur = {"ticker": "APC", "exchCode": "GY", "currency": "EUR"}
        assert pick_best_result([usd, eur]) == eur

    def test_exchange_priority_gy_over_na(self):
        na = {"ticker": "AAPL", "exchCode": "NA", "currency": "EUR"}
        gy = {"ticker": "APC", "exchCode": "GY", "currency": "EUR"}
        assert pick_best_result([na, gy]) == gy

    def test_exchange_priority_na_over_ln(self):
        ln = {"ticker": "AAPL", "exchCode": "LN", "currency": "EUR"}
        na = {"ticker": "APC", "exchCode": "NA", "currency": "EUR"}
        assert pick_best_result([ln, na]) == na

    def test_falls_back_to_first_if_no_priority_exchange(self):
        first = {"ticker": "X", "exchCode": "OTHER", "currency": "EUR"}
        second = {"ticker": "Y", "exchCode": "ALSO_OTHER", "currency": "EUR"}
        assert pick_best_result([first, second]) == first

    def test_no_eur_falls_back_to_all_results(self):
        usd = {"ticker": "AAPL", "exchCode": "GY", "currency": "USD"}
        assert pick_best_result([usd]) == usd

    def test_non_eur_uses_priority_exchange(self):
        usd_other = {"ticker": "A", "exchCode": "OTHER", "currency": "USD"}
        usd_gy = {"ticker": "B", "exchCode": "GY", "currency": "USD"}
        assert pick_best_result([usd_other, usd_gy]) == usd_gy
