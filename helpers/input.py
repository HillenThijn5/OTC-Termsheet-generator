# helpers/data_schema.py
from copy import deepcopy
from typing import List, Dict, Any
from datetime import date

from data.dates import compute_effective_date, compute_maturity_date


def _today_str():
    d = date.today()
    return f"{d.day:02d} {d.strftime('%B %Y')}"


# =========================================================
# 1. SCHEMA (contract between GUI / SQL / generator)
# =========================================================

EMPTY_SCHEMA: Dict[str, Any] = {
    # --- Basic deal info (GUI step 1) ---
    "title": "",
    "settlement_currency": "",
    "notional_amount": "",
    "counterparty_a": "",
    "counterparty_b": "",
    "trade_date": "",
    "offset": "",
    "min"   :"",
    "maturity":"",
    "effective_date": "",
    "expiration_date": "",
    "maturity_date": "",
    "upfront": "",
    "floating_rate": "",
    "suff": "",
    "suff_later": "",
    "start_day": "",
    "start_month": "",
    "start_month_later": "",
    "spread"        :"",
    "memory"        :"",
    "strike_date": "",
    "floating_payment_period": "",
    "rate_determination": "",
    # --- Product specifics ---
    "conditional_coupon": "",
    "period": "",
    "trigger_level": "",
    "coupon_barrier": "",
    "redemption_barrier": "",
    "underlying_type": "",
    "obs_shift": "",
    "period_start_date_bd": "",
    "i_here" : "",
    "i_and_t_here" : "",
    # --- Underlyings (step 2: SQL dropdown) ---
    # GUI kiest IDs / names, SQL vult details
    "underlyings": [],  # List[{"id": ..., "name": ..., "ticker": ..., "country": ...}]

    # --- Dates (step 3: derived, NOT GUI input) ---
    "observation_dates": [],

}


# =========================================================
# 2. DEFAULTS (alleen voor development / testen)
# =========================================================

DEFAULT_DATA: Dict[str, Any] = {
    "title": "",
    "settlement_currency": "EUR",
    "notional_amount": "",
    "counterparty_a": " ",
    "counterparty_b": "Van Lanschot Kempen N.V.",
    "trade_date": _today_str(),
    "strike_date": _today_str(),
    "effective_date": "",
    "maturity_date": "",
    "maturity": "",
    "upfront": "",
    "floating_rate": " ",
    "spread"        :"",
    "offset_t": "5",
    "memory": "Yes",
    'obs_shift'
    "floating_payment_period": "",  # choose whatever default you want
    "rate_determination": "",
    "obs_shift": "5",
    "conditional_coupon": "",
    "period"            : "p.a.",
    "trigger_level": "",
    "coupon_barrier": "",
    "redemption_barrier": "",
    "underlying_type": "Worst Performer",

    # Underlyings are already structured for SQL later
    "underlyings": [



    ],

    # Dates are placeholders for now
    "observation_dates": [],
}


# =========================================================
# 3. PUBLIC API (generator gebruikt ALLEEN dit)
# =========================================================

def get_data(overrides: Dict[str, Any] | None = None) -> Dict[str, Any]:
    data = deepcopy(EMPTY_SCHEMA)
    data.update(deepcopy(DEFAULT_DATA))
    if overrides:
        data.update(overrides)

    try:
        offset = int(data.get("offset_t") or 5)
    except ValueError:
        offset = 5

    data["effective_date"] = compute_effective_date(data.get("strike_date"), offset_bd=offset)
    data["maturity_date"] = compute_maturity_date(data.get("effective_date"), data.get("maturity"))

    return data

