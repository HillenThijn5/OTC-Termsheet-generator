# docgen/data/dropdown_sources.py

from functools import lru_cache
from data.sql import fetch_all_funds, fetch_all_baskets
from data.dropdown_static import _BASKET_TYPE_MAP


@lru_cache(maxsize=1)
def _load_dropdown_data():
    """
    Loads funds/baskets from SQL ONCE (cached).
    No import-time DB calls anymore.
    """
    FUNDS = fetch_all_funds()
    BASKETS = fetch_all_baskets()

    fund_options = [f"F{fid}: {desc}" for fid, desc, *_ in FUNDS]
    basket_options = [f"B{bid}: {desc}" for bid, desc, *_ in BASKETS]
    underlying_options = fund_options + basket_options

    by_label = {}

    # Funds
    for fid, desc, isin, ticker, fund_type in FUNDS:
        label = f"F{fid}: {desc}"
        by_label[label] = {
            "kind": "FUND",
            "id": fid,
            "name": desc,
            "isin": isin,
            "ticker": ticker,
            "fund_type": fund_type,
        }

    # Baskets (bid, desc, b_type)
    for bid, desc, b_type in BASKETS:
        long_type, short_type = _BASKET_TYPE_MAP.get(
            b_type.lower(), (b_type, b_type.upper())
        )
        label = f"B{bid}: {desc}"
        by_label[label] = {
            "kind": "BASKET",
            "id": bid,
            "name": desc,
            "underlying_type": long_type,   # e.g. "Worst Performer"
            "underlying_code": short_type,  # e.g. "WO"
        }

    return underlying_options, by_label


def get_underlying_options():
    return _load_dropdown_data()[0]


def get_underlyings_by_label():
    return _load_dropdown_data()[1]