from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

import config


def new_doc() -> Document:
    d = Document()
    s = d.sections[0]
    s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(2.5), Cm(1.5), Cm(2), Cm(2)
    st = d.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(13)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.paragraph_format.line_spacing = 1.15
    for name, size in (("Heading 1", 15), ("Heading 2", 14), ("Heading 3", 13)):
        h = d.styles[name]
        h.font.name = "Times New Roman"; h.font.size = Pt(size); h.font.bold = True
        h.font.color.rgb = None
        h.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    return d


def title_page(d: Document, number: int, title: str, subtitle: str = ""):
    def center(text, size=13, bold=False, after=6):
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(after)
        r = p.add_run(text); r.font.size = Pt(size); r.bold = bold
        return p
    center(config.UNIVERSITY)
    center(config.ORGANIZATION)
    center(config.FACULTY, after=100)
    center(f"ОТЧЁТ ПО ЛАБОРАТОРНОЙ РАБОТЕ №{number}", 16, True, 12)
    center(title, 14, True, 6)
    if subtitle:
        center(subtitle, 12, False, 6)
    center(f"по дисциплине «{config.DISCIPLINE}»", after=80)
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.add_run(config.STUDENT + "\n" + config.TEACHER)
    for _ in range(6):
        d.add_paragraph()
    center(config.CITY_YEAR)
    d.add_page_break()


def h1(d, t): return d.add_heading(t, 1)
def h2(d, t): return d.add_heading(t, 2)


def para(d, text, bold=False, italic=False):
    p = d.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(1.0)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(text); r.bold = bold; r.italic = italic
    return p


def bullets(d, items):
    for it in items:
        d.add_paragraph(str(it), style="List Bullet")


def numbered(d, items):
    for it in items:
        d.add_paragraph(str(it), style="List Number")


def _shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def table(d, header, rows, widths=None, font=10, caption=None):
    if caption:
        p = d.add_paragraph(caption)
        p.paragraph_format.space_after = Pt(2)
        p.runs[0].italic = True
    t = d.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(str(h)); r.bold = True; r.font.size = Pt(font)
        _shade(c, "D9E2F3")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run("" if v is None else str(v)); r.font.size = Pt(font)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    # повтор шапки на страницах
    trPr = t.rows[0]._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader"); el.set(qn("w:val"), "true"); trPr.append(el)
    d.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def code(d, text, size=8):
    for line in text.rstrip().split("\n"):
        p = d.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(line if line else " ")
        r.font.name = "Consolas"; r.font.size = Pt(size)
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")


def picture(d, path, width_cm=16.5, caption=None):
    d.add_picture(path, width=Cm(width_cm))
    d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if caption:
        p = d.add_paragraph(caption); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.runs[0].italic = True


def qa(d, pairs):
    for i, (q, a) in enumerate(pairs, 1):
        p = d.add_paragraph()
        r = p.add_run(f"{i}. {q}"); r.bold = True
        p.paragraph_format.space_after = Pt(1)
        para(d, a)
