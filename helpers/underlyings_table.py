from .word_utils import (
    set_cell_text,
    set_table_borders,
    set_table_font_everywhere,
    set_table_col_widths,
    delete_paragraph,
)


def _ticker_to_index_tag(t: str, fund_type: str = "") -> str:
    """
    Add <INDEX> ONLY for real indices.
    """
    if not t:
        return ""

    s = str(t).strip()

    if fund_type.upper() != "INDEX":
        return s  # equity / ETF → NEVER add <INDEX>

    if "<INDEX>" in s.upper():
        return s

    if s.lower().endswith(" index"):
        s = s[:-len(" index")].rstrip()

    return f"{s} <INDEX>"


def _infer_id_header(underlyings) -> str:
    """
    Decide column header based on the identifiers actually used:
    - only indices  -> 'BB Ticker'
    - only equities -> 'ISIN'
    - mixed        -> 'BB Ticker/ISIN'
    """

    kinds = []

    for u in underlyings:
        v = (u.get("ticker") or "").strip().upper()

        v = (u.get("ticker") or "").strip().upper()
        fund_type = (u.get("fund_type") or "").strip().upper()

        # normalize escaped tag variants
        v_norm = v.replace("\\<INDEX\\>", "<INDEX>").replace("\\<INDEX>", "<INDEX>").replace("<INDEX\\>", "<INDEX>")

        if "<INDEX>" in v_norm or fund_type == "INDEX" or v_norm.endswith(" INDEX"):
            kinds.append("INDEX")
        elif len(v_norm) == 12 and v_norm.isalnum():
            kinds.append("EQUITY")
        else:
            kinds.append("UNKNOWN")

    if not kinds:
        return "BB Ticker/ISIN"

    if all(k == "INDEX" for k in kinds):
        return "BB Ticker"

    if all(k == "EQUITY" for k in kinds):
        return "ISIN"

    return "BB Ticker/ISIN"



def build_underlyings_table_in_cell(cell, underlyings, font_name="Lato", size_pt=8):
    # Remove leading empty paragraph(s) so no white line above the nested table
    while cell.paragraphs and cell.paragraphs[0].text.strip() == "":
        delete_paragraph(cell.paragraphs[0])

    multiple = len(underlyings) > 1
    cols = 4 if multiple else 3
    rows = len(underlyings) + 1

    table = cell.add_table(rows=rows, cols=cols)

    try:
        table.style = "Table Grid"
    except KeyError:
        pass

    set_table_borders(table, size=4, color="000000")

    # ---- dynamic header ----

    id_header = _infer_id_header(underlyings)

    # Column widths + headers
    if multiple:
        set_table_col_widths(table, widths_cm=(0.9, 6.5, 3.4, 3.2))
        headers = [
            "(i)",
            "Underlying (i)",
            f"{id_header}(i)",
            "Initial Underlying Level(i)",
        ]
    else:
        set_table_col_widths(table, widths_cm=(7.8, 3.8, 3.2))
        headers = [
            "Underlying",
            id_header,
            "Initial Underlying Level",
        ]

    for j, h in enumerate(headers):
        set_cell_text(
            table.cell(0, j),
            h,
            font_name=font_name,
            size_pt=size_pt,
            bold=True,
        )

    # ---- data rows ----
    for i, u in enumerate(underlyings, start=1):
        if multiple:
            set_cell_text(table.cell(i, 0), str(i), font_name, size_pt)
            set_cell_text(table.cell(i, 1), u.get("name", ""), font_name, size_pt)
            display = _ticker_to_index_tag(
                u.get("ticker", ""),
                u.get("fund_type", "")
            )

            set_cell_text(
                table.cell(i, 2),
                display,
                font_name,
                size_pt,
            )
            set_cell_text(
                table.cell(i, 3),
                u.get("initial_level", "TBD"),
                font_name,
                size_pt,
            )
        else:
            set_cell_text(table.cell(i, 0), u.get("name", ""), font_name, size_pt)
            set_cell_text(
                table.cell(i, 1),
                _ticker_to_index_tag(
                    u.get("ticker", ""),
                    u.get("fund_type", "")
                ),
                font_name,
                size_pt,
            )
            set_cell_text(
                table.cell(i, 2),
                u.get("initial_level", "TBD"),
                font_name,
                size_pt,
            )

    set_table_font_everywhere(table, font_name=font_name, size_pt=size_pt)

