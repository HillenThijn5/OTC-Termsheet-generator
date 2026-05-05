import re
import pandas as pd
from pandas.tseries.offsets import BDay, CustomBusinessDay
from data.dropdown_static import COUPON_PERIODS

_WEEKEND_BD = BDay()

def bd_from_holidays(holidays: list[str] | None):
    """
    holidays: list of 'YYYY-MM-DD' strings (or None/empty).
    Returns a pandas business-day offset that skips weekends + these holidays.
    """
    if holidays:
        return CustomBusinessDay(holidays=pd.to_datetime(holidays))
    return _WEEKEND_BD

# internal alias kept for backward compat
_bd_from_holidays = bd_from_holidays


def _mod_following(dt: pd.Timestamp, BD) -> pd.Timestamp:
    """
    Modified Following Business Day Convention:
    Advance to the next business day; if that crosses into the next calendar
    month, retreat to the preceding business day instead.
    """
    next_bd = BD.rollforward(dt)
    if next_bd.month != dt.month:
        return BD.rollback(dt)
    return next_bd


def _add_n_bdays(start: pd.Timestamp, n: int, BD) -> pd.Timestamp:
    """
    Add exactly n business days by stepping one day at a time.
    Avoids pandas-multiplication quirks with CustomBusinessDay (n > 1).
    """
    result = start
    for _ in range(n):
        result = BD.rollforward(result + pd.Timedelta(days=1))
    return result




# =========================================================
# Utilities
# =========================================================




def parse_maturity_years(maturity: str) -> int:
    """ '5Y' -> 5 """
    return int(maturity.upper().replace("Y", ""))




def _fmt_long(d):
    return d.strftime("%d %B %Y")


# =========================================================
# Observation schedule
# =========================================================

def generate_observation_schedule(
    strike_date,
    maturity: str,
    coupon_period: str,
    payment_offset: int = 5,
    holidays: list[str] | None = None,              # underlying/observation calendar
    payment_holidays: list[str] | None = None,      # payment/settlement calendar
):
    BD_obs = _bd_from_holidays(holidays)
    BD_pay = _bd_from_holidays(payment_holidays)    # if None -> weekend-only

    strike = BD_obs.rollforward(pd.Timestamp(strike_date))

    total_years = parse_maturity_years(maturity)
    step_months = dict(COUPON_PERIODS).get(coupon_period, 12)
    total_months = total_years * 12

    rows = []
    t = 1
    m = step_months
    while m <= total_months:
        # Modified Following: advance to next BD, but don't cross the month boundary
        obs = _mod_following(strike + pd.DateOffset(months=m), BD_obs)

        # Payment date: count exactly payment_offset business days (holiday-safe)
        pay = _add_n_bdays(obs, payment_offset, BD_pay)

        rows.append({
            "t": t,
            "observation_date": _fmt_long(obs),
            "payment_date": _fmt_long(pay),
        })
        t += 1
        m += step_months

    return rows


# =========================================================
# Floating leg schedule
# =========================================================



# =========================================================
# Deal-level dates
# =========================================================

def compute_effective_date(strike_date, offset_bd: int = 5, holidays: list[str] | None = None):
    if not strike_date:
        return ""
    BD = _bd_from_holidays(holidays)

    # Align to a business day first (Following convention for the input date)
    strike = BD.rollforward(pd.Timestamp(strike_date))

    # Add exactly offset_bd business days, counting holidays correctly
    eff = _add_n_bdays(strike, offset_bd, BD)
    return _fmt_long(eff)

def compute_maturity_date(effective_date, maturity: str, holidays: list[str] | None = None):
    if not effective_date or not maturity:
        return ""
    BD = _bd_from_holidays(holidays)
    years = parse_maturity_years(maturity)
    mat = pd.Timestamp(effective_date) + pd.DateOffset(years=years)
    # Modified Following: don't let the maturity date spill into the next month
    mat = _mod_following(mat, BD)
    return _fmt_long(mat)