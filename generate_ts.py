from docx import Document

from docx.oxml.ns import qn
from docx.oxml import OxmlElement


from helpers.underlyings_table import build_underlyings_table_in_cell
from helpers.dates_table import build_dates_table_in_cell
from helpers.word_utils import replace_placeholders_everywhere

UNDERLYINGS_MARKER = "{{UNDERLYINGS_TABLE_HERE}}"
DATES_MARKER = "{{DATES_TABLE_HERE}}"



def find_marker_cell(doc, marker: str):
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if marker in cell.text:
                    return cell
    return None





def generate_doc(template_path: str, output_path: str, contents: dict):
    doc = Document(template_path)

    # 1) Replace scalar placeholders (no lists/dicts)
    scalar_mapping = {
        k: v for k, v in contents.items()
        if not isinstance(v, (list, dict))
    }
    replace_placeholders_everywhere(doc, scalar_mapping)

    # 2) Insert Underlyings table
    ucell = find_marker_cell(doc, UNDERLYINGS_MARKER)
    if ucell is None:
        raise ValueError(f"Marker {UNDERLYINGS_MARKER} not found in any table cell.")
    ucell.text = ""
    build_underlyings_table_in_cell(
        ucell,
        contents["underlyings"],
        font_name="Lato",
        size_pt=8
    )

    # 3) Insert Observation dates table
    dcell = find_marker_cell(doc, DATES_MARKER)
    if dcell is None:
        raise ValueError(f"Marker {DATES_MARKER} not found in any table cell.")
    dcell.text = ""
    build_dates_table_in_cell(
        dcell,
        contents["observation_dates"],
        font_name="Lato",
        size_pt=8
    )

    for p in doc.paragraphs:
        for r in p.runs:
            rPr = r._element.get_or_add_rPr()
            rPr.append(OxmlElement("w:noProof"))

    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for r in p.runs:
                        rPr = r._element.get_or_add_rPr()
                        rPr.append(OxmlElement("w:noProof"))

    doc.save(output_path)


