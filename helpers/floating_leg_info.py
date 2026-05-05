from data.dropdown_static import RATE_PAYMENT_PERIODS
import pandas as pd
from datetime import datetime
from pandas.tseries.offsets import CustomBusinessDay
from data.dates import bd_from_holidays


def allowed_payment_periods(floating_rate: str) -> list[str]:
    """
    Returns allowed payment period labels for a given floating rate.
    Pure business logic – no GUI code.
    """
    return RATE_PAYMENT_PERIODS.get(floating_rate, [])



def build_rate_terms(data: dict) -> dict:
    rate = (data.get("floating_rate") or "").upper()

    # only compounding case needs text now
    if any(x in rate for x in ("SOFR", "SONIA", "ESTR", "€STR")):
        period = (data.get("floating_payment_period") or "").strip().lower()
        period_words = "annually" if period == "p.a." else period
        data["rate_determination"] = f"Compounding (paid {period_words})"
    else:
        data["rate_determination"] = ""

    return data


MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

PERIOD_TO_MONTH_OFFSET = {
    "monthly": 1,
    "quarterly": 3,
    "semi-annually": 6,
    "p.a.": 12,
}
def ordinal_suffix(n: int) -> str:
    n = int(n)
    if 11 <= (n % 100) <= 13:
        return "th"
    last = n % 10
    if last == 1:
        return "st"
    if last == 2:
        return "nd"
    if last == 3:
        return "rd"
    return "th"

def build_floating_leg_text(data: dict) -> dict:
    """
    Builds bookmark values for Floating Leg Payment Dates text.

    Schedule part (no BD logic):
      - start_day
      - start_month
      - start_month_later

    Real date part (WITH BD logic):
      - period_start_date_bd
    """

    eff = data.get("effective_date")
    period = data.get("floating_payment_period")

    if not eff or not period:
        return data

    # effective_date format: '16 March 2026'
    dt = datetime.strptime(eff, "%d %B %Y")

    # ---- schedule text (NO business day logic) ----
    data["start_day"] = str(dt.day)
    data["start_month"] = MONTHS[dt.month - 1]
    data["suff"] = ordinal_suffix(dt.day)
    data["suff_later"] = ordinal_suffix(dt.day)  # same day number

    offset = PERIOD_TO_MONTH_OFFSET.get(period)
    if offset:
        later_month_index = (dt.month - 1 + offset) % 12
        data["start_month_later"] = MONTHS[later_month_index]
    else:
        data["start_month_later"] = ""

    # ---- real start date (WITH business day logic) ----
    year = dt.year
    calendar_start = datetime.strptime(
        f"{data['start_day']} {data['start_month_later']} {year}",
        "%d %B %Y"
    )

    BD = bd_from_holidays(data.get("holidays"))

    start_bd = pd.Timestamp(calendar_start)
    start_bd = BD.rollforward(start_bd)

    data["period_start_date_bd"] = start_bd.strftime("%d %B %Y")

    return data