# docgen/helpers/dataloader.py

from helpers.input import get_data
from helpers.title import title_maker
from helpers.floating_leg_info import build_rate_terms, build_floating_leg_text

from data.dropdown_sources import get_underlyings_by_label
from data.sql import fetch_basket_funds, fetch_holidays_for_product
from data.dates import (
    compute_effective_date,
    compute_maturity_date,
    generate_observation_schedule,
)


def build_payload(overrides: dict) -> dict:
    """
    Pure business/domain assembly:
    - merges defaults + overrides (schema)
    - resolves underlyings (fund vs basket via SQL)
    - fetches holidays for product (fund or basket)
    - recomputes effective/maturity + observation schedule with holidays
    - sets i_here / i_and_t_here
    - builds title + memory wording
    - builds floating leg text + rate determination text

    No GUI code. No Word/docx code.
    """
    data = get_data(overrides)

    selected_label = (overrides.get("underlyings") or "").strip()

    data["underlyings"] = []
    underlying_holidays = []  # <-- ALWAYS initialize so it exists
    payment_holidays = None  # <-- weekend-only (matches GUI); keep as None for now


    if selected_label:
        by_label = get_underlyings_by_label()
        u = by_label[selected_label]

        if u["kind"] == "FUND":
            pt = (u.get("ticker") or "").strip()
            if pt.endswith(" Equity"):
                identifier = u.get("isin") or ""
            elif pt.endswith(" Index"):
                identifier = pt.replace(" Index", "").strip()
            else:
                identifier = pt or (u.get("isin") or "")

            data["underlyings"] = [{
                "name": u.get("name", ""),
                "ticker": identifier,
                "initial_level": "TBD",
                "fund_type": u.get("fund_type", ""),
            }]

            # single underlying -> force type
            data["underlying_type"] = "Single Underlying"
            data["underlying_type_code"] = ""

            # <-- NEW: holidays for this fund

            underlying_holidays = fetch_holidays_for_product(fund_id=u["id"])
            data["holidays"] = underlying_holidays



        elif u["kind"] == "BASKET":
            data["underlying_type"] = u.get("underlying_type", "")
            data["underlying_type_code"] = u.get("underlying_code", "")

            rows = fetch_basket_funds(u["id"])
            data["underlyings"] = []
            for _, name, isin, ticker, fund_type in rows:
                # override wrong DB FundType using Bloomberg ticker suffix
                t = (ticker or "").upper()
                if " EQUITY" in t:
                    fund_type = "Equity"
                elif " INDEX" in t:
                    fund_type = "Index"

                identifier = isin if fund_type == "Equity" else f"{ticker} <INDEX>"

                data["underlyings"].append({
                    "name": name,
                    "ticker": identifier,
                    "initial_level": "TBD",
                    "fund_type": fund_type,
                })


            # <-- NEW: holidays for this basket (all funds inside)
            underlying_holidays = fetch_holidays_for_product(basket_id=u["id"])
            data["holidays"] = underlying_holidays
    # --- Recompute dates + observation schedule WITH holidays (holiday-aware)
    # (this overrides whatever get_data computed without holidays)
    try:
        offset = int(overrides.get("offset_t"))
    except ValueError:
        offset = 5
    print("DEBUG offset used in payload =", offset)

    payment_holidays = None
    # payment/settlement calendar

    data["effective_date"] = compute_effective_date(
        data.get("strike_date"),
        offset_bd=offset,
        holidays=payment_holidays,  # <-- payment calendar (None = weekend-only)
    )

    data["maturity_date"] = compute_maturity_date(
        data.get("effective_date"),
        data.get("maturity"),
        holidays=payment_holidays,  # <-- payment calendar
    )

    data["observation_dates"] = generate_observation_schedule(
        strike_date=data.get("strike_date"),
        maturity=data.get("maturity"),
        coupon_period=data.get("period"),
        payment_offset=offset,
        holidays=underlying_holidays,  # <-- observation calendar
        payment_holidays=payment_holidays  # <-- payment calendar
    )

    if data["observation_dates"]:
        data["expiration_date"] = data["observation_dates"][-1]["observation_date"]
    else:
        data["expiration_date"] = ""

    # --- (i) placeholders (depends on multiple underlyings)
    data["i_here"] = "(i)" if len(data.get("underlyings", [])) > 1 else ""
    data["i_and_t_here"] = "(i ,t)" if len(data.get("underlyings", [])) > 1 else "(t)"
    data["min"] = "MIN" if len(data.get("underlyings", [])) > 1 else ""

    # --- Title + memory wording
    memory_bool = (data.get("memory") == "Yes")
    data["title"] = title_maker(
        maturity=data.get("maturity", ""),
        memory=memory_bool,
        underlyings=data.get("underlyings", []),
    )
    data["memory"] = "Applicable" if memory_bool else "Not Applicable"

    # --- Floating leg related text fields
    data = build_rate_terms(data)
    data = build_floating_leg_text(data)

    return data