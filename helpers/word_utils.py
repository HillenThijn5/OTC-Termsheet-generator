from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor


def delete_paragraph(paragraph):
    """
    Remove a paragraph from the document/cell.
    """
    p = paragraph._element
    p.getparent().remove(p)
    paragraph._p = paragraph._element = None


def set_cell_text(cell, text, font_name="Lato", size_pt=8, bold=False):
    """
    Clear a cell and set text with consistent font styling.
    """
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(str(text) if text is not None else "")
    run.bold = bool(bold)
    run.font.name = font_name
    run.font.size = Pt(size_pt)

    # Ensure font also applies in Word for East Asian font slots
    rFonts = run._element.rPr.rFonts
    rFonts.set(qn("w:eastAsia"), font_name)
    return run


def set_table_font_everywhere(table, font_name="Lato", size_pt=8):
    """
    Force font on all runs in a table.
    """
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.name = font_name
                    run.font.size = Pt(size_pt)
                    rFonts = run._element.rPr.rFonts
                    rFonts.set(qn("w:eastAsia"), font_name)


def set_table_col_widths(table, widths_cm):
    """
    widths_cm: iterable like (3.5, 3.5, 3.5)
    """
    table.autofit = False
    for row in table.rows:
        for idx, w in enumerate(widths_cm):
            row.cells[idx].width = Cm(w)


def set_table_borders(table, size=4, color="000000"):
    """
    Apply borders to a table using XML.
    size is in eighths of a point (Word units).
    """
    tbl = table._element
    tblPr = tbl.tblPr

    tblBorders = tblPr.find(qn("w:tblBorders"))
    if tblBorders is None:
        tblBorders = OxmlElement("w:tblBorders")
        tblPr.append(tblBorders)

    def _set_edge(edge_name):
        edge = tblBorders.find(qn(f"w:{edge_name}"))
        if edge is None:
            edge = OxmlElement(f"w:{edge_name}")
            tblBorders.append(edge)
        edge.set(qn("w:val"), "single")
        edge.set(qn("w:sz"), str(size))
        edge.set(qn("w:space"), "0")
        edge.set(qn("w:color"), color)

    for edge_name in ("top", "left", "bottom", "right", "insideH", "insideV"):
        _set_edge(edge_name)


def set_paragraph_font(paragraph, font_name="Lato", size_pt=8):
    for run in paragraph.runs:
        run.font.name = font_name
        run.font.size = Pt(size_pt)

        # Important for Word to *really* use the font
        rFonts = run._element.rPr.rFonts
        rFonts.set(qn("w:eastAsia"), font_name)


def replace_title_paragraph(paragraph, title_text):
    """
    Completely replaces the paragraph with a single Bitter SemiBold run.
    """

    # 1) Remove ALL existing runs/text (this is the key)
    paragraph.clear()

    # 2) Create exactly ONE run
    run = paragraph.add_run(str(title_text))

    # 3) Apply title styling
    font_name = "Bitter SemiBold"
    run.font.name = font_name
    run.font.size = Pt(16)
    run.font.color.rgb = RGBColor(0xE9, 0x9C, 0xB4)

    # 4) Force all font slots so Word cannot override
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)
    rFonts.set(qn("w:cs"), font_name)
    rFonts.set(qn("w:eastAsia"), font_name)

def replace_placeholders_in_paragraph(paragraph, mapping):
    text = paragraph.text

    # --- TITLE: full paragraph replacement
    if "{{title}}" in text or "{{ title }}" in text:
        replace_title_paragraph(paragraph, mapping.get("title", ""))
        return

    # --- all other placeholders (Lato 8)
    original = text
    for k, v in mapping.items():
        if k == "title":
            continue
        text = text.replace(f"{{{{ {k} }}}}", str(v))
        text = text.replace(f"{{{{{k}}}}}", str(v))

    if text != original:
        paragraph.text = text
        for run in paragraph.runs:
            run.font.name = "Lato"
            run.font.size = Pt(8)



def replace_placeholders_everywhere(doc, mapping: dict):
    # Body paragraphs
    for p in doc.paragraphs:
        replace_placeholders_in_paragraph(p, mapping)

    # Tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    replace_placeholders_in_paragraph(p, mapping)