

from .word_utils import (
    set_cell_text,
    set_table_borders,
    set_table_font_everywhere,
    set_table_col_widths,
    delete_paragraph,
)

def build_dates_table_in_cell(cell, dates, font_name="Lato", size_pt=8):
    """
    dates: list of dicts, e.g.
      [{"t": 1, "observation_date": "19 February 2027", "payment_date": "26 February 2027"}, ...]
    If "t" is missing, it is auto-filled 1..n.
    If any row contains "payment_date", a 3rd column is added.
    """

    # --- remove any leading empty paragraph(s) to avoid a blank line above the nested table
    while cell.paragraphs and cell.paragraphs[0].text.strip() == "":
        delete_paragraph(cell.paragraphs[0])

    # Determine whether we need Payment Date column
    has_payment = any((d.get("payment_date") or d.get("paymentDate")) for d in dates)

    cols = 3 if has_payment else 2
    rows = len(dates) + 1  # header row

    table = cell.add_table(rows=rows, cols=cols)

    # Style (if present)
    try:
        table.style = "Table Grid"
    except KeyError:
        pass

    set_table_borders(table, size=4, color="000000")

    # Widths (t col small, dates cols wider)
    # These are starter widths; you can still autofit in Word afterwards as you did.
    if has_payment:
        # t | Observation | Payment
        set_table_col_widths(table, widths_cm=(1.0, 6.8, 6.2))
        headers = ["t", "Observation Date(t)", "Payment Date(t)"]
    else:
        # t | Observation
        set_table_col_widths(table, widths_cm=(1.0, 13.0))
        headers = ["t", "Observation Date(t)"]

    # Header row
    for j, h in enumerate(headers):
        set_cell_text(table.cell(0, j), h, font_name=font_name, size_pt=size_pt, bold=True)

    # Body
    for idx, d in enumerate(dates, start=1):
        t_val = d.get("t", idx)

        obs = d.get("observation_date", d.get("observationDate", ""))
        pay = d.get("payment_date", d.get("paymentDate", ""))

        set_cell_text(table.cell(idx, 0), str(t_val), font_name, size_pt)

        if has_payment:
            set_cell_text(table.cell(idx, 1), str(obs), font_name, size_pt)
            set_cell_text(table.cell(idx, 2), str(pay), font_name, size_pt)
        else:
            set_cell_text(table.cell(idx, 1), str(obs), font_name, size_pt)

    set_table_font_everywhere(table, font_name=font_name, size_pt=size_pt)

    # --- Required trailing paragraph, but make it visually zero to remove space after the table
