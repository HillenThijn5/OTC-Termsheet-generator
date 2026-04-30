import re

# docgen/helpers/title.py
import re

def _clean_ticker(t: str) -> str:
    if not t:
        return ""
    s = str(t).strip()
    s = re.sub(r"\s+\<INDEX\>\s*$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s+(Index|Equity|Corp|Curncy|Comdty)\s*$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s

def title_maker(maturity, memory, underlyings):
    underlyings = underlyings if isinstance(underlyings, list) else []
    def _title_part(u):
        if u.get("fund_type") == "Index":
            return (u.get("ticker", "") or "").replace("<INDEX>", "").replace(" Index", "").strip()
        return u.get("name", "")

    underlyings_txt = " / ".join(_title_part(u) for u in underlyings) if underlyings else ""
    type_part = " Memory" if memory else ""
    return f"OTC {maturity}{type_part} Phoenix Autocallable Swap linked to {underlyings_txt}"