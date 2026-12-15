"""Оформление отчётов по требованиям методички ТПИС (раздел 1.3)."""

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

DISCIPLINE = "Технологии проектирования и сопровождения информационных систем"
TOPIC = "Информационная система управления заявками сервисного центра по ремонту компьютерной и бытовой техники"
STUDENT = "Квицель В. А."
TEACHER = "Полетайкин А. Н."


class Report:
    def __init__(self, number, theme):
        self.number = number
        self.theme = theme
        self.doc = Document()
        self.fig = 0
        self.tab = 0
        self._setup()
        self._title_page()

    # ------------------------------------------------------------ оформление
    def _setup(self):
        sec = self.doc.sections[0]
        sec.page_height, sec.page_width = Cm(29.7), Cm(21)
        sec.left_margin, sec.right_margin = Cm(3), Cm(1)
        sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)
        sec.different_first_page_header_footer = True
        style = self.doc.styles["Normal"]
        style.font.name = "Times New Roman"
        style.font.size = Pt(14)
        style.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        pf = style.paragraph_format
        pf.line_spacing = 1.5
        pf.space_after = Pt(0)
        pf.space_before = Pt(0)
        pf.first_line_indent = Cm(1.5)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        footer = sec.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer.paragraph_format.first_line_indent = Cm(0)
        self._field(footer.add_run(), "PAGE")

    @staticmethod
    def _field(run, code):
        for tag, text in (("begin", None), (None, code), ("end", None)):
            if tag:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), tag)
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = text
            run._r.append(el)

    def _center(self, text, bold=False, size=14, space_after=0, caps=False):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(space_after)
        r = p.add_run(text.upper() if caps else text)
        r.bold = bold
        r.font.size = Pt(size)
        return p

    def _title_page(self):
        c = self._center
        c("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ", size=12)
        c("Федеральное государственное бюджетное образовательное учреждение высшего образования", size=12)
        c("«КУБАНСКИЙ ГОСУДАРСТВЕННЫЙ УНИВЕРСИТЕТ»", bold=True, size=12)
        c("(ФГБОУ ВО «КубГУ»)", size=12, space_after=12)
        c("Факультет компьютерных технологий и прикладной математики")
        c("Кафедра информационных технологий", space_after=110)
        c("ОТЧЁТ", bold=True, space_after=6)
        c(f"о выполнении лабораторной работы № {self.number}")
        c(f"по дисциплине «{DISCIPLINE}»", space_after=12)
        c(f"Тема: «{self.theme}»", bold=True, space_after=12)
        c(f"Индивидуальная тема: «{TOPIC}»", space_after=90)
        for left, lines in (("Выполнил", ["студент группы ПИ61, 2 курс магистратуры,", "направление 09.04.03",
                                          "Прикладная информатика", STUDENT]),
                            ("Проверил", ["доцент кафедры ИТ", TEACHER])):
            p = self.doc.add_paragraph()
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.left_indent = Cm(7.5)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(12)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.add_run(f"{left}: ").bold = True
            for i, line in enumerate(lines):
                run = p.add_run(line)
                if i < len(lines) - 1:
                    run.add_break()
        p = c("Краснодар 2026")
        p.paragraph_format.space_before = Pt(90)
        p.runs[0].add_break(WD_BREAK.PAGE)

    # ------------------------------------------------------------ содержимое
    def heading(self, text, level=1):
        p = self.doc.add_paragraph()
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(12 if level == 1 else 6)
        p.paragraph_format.space_after = Pt(6)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(text)
        r.bold = True
        return p

    def para(self, text, indent=True, align=None):
        p = self.doc.add_paragraph()
        if not indent:
            p.paragraph_format.first_line_indent = Cm(0)
        if align:
            p.alignment = align
        self._rich(p, text)
        return p

    def _rich(self, p, text):
        """**жирный**, [[выделить жёлтым]]."""
        import re
        for part in re.split(r"(\*\*.+?\*\*|\[\[.+?\]\])", text):
            if part.startswith("**"):
                p.add_run(part[2:-2]).bold = True
            elif part.startswith("[["):
                r = p.add_run(part[2:-2])
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW
            elif part:
                p.add_run(part)

    def bullets(self, items, marker="–"):
        for it in items:
            p = self.doc.add_paragraph()
            self._rich(p, f"{marker} {it}")

    def numbered(self, items):
        for i, it in enumerate(items, 1):
            p = self.doc.add_paragraph()
            self._rich(p, f"{i}) {it}")

    def figure(self, path, caption, width_cm=16):
        self.fig += 1
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.line_spacing = 1.0
        p.add_run().add_picture(str(path), width=Cm(width_cm))
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.first_line_indent = Cm(0)
        cap.paragraph_format.space_after = Pt(6)
        cap.add_run(f"Рисунок {self.fig} – {caption}")
        return self.fig

    def next_fig(self):
        return self.fig + 1

    def next_tab(self):
        return self.tab + 1

    def table(self, caption, header, rows, widths=None, size=12):
        self.tab += 1
        cap = self.doc.add_paragraph()
        cap.paragraph_format.first_line_indent = Cm(0)
        cap.paragraph_format.keep_with_next = True
        cap.paragraph_format.space_before = Pt(6)
        cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cap.add_run(f"Таблица {self.tab} – {caption}")
        t = self.doc.add_table(rows=1, cols=len(header))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, h in enumerate(header):
            self._cell(t.rows[0].cells[i], h, size, bold=True, center=True)
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                self._cell(cells[i], str(v), size)
        if widths:
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Cm(w)
        tr = t.rows[0]._tr
        trPr = tr.get_or_add_trPr()
        el = OxmlElement("w:tblHeader")
        el.set(qn("w:val"), "true")
        trPr.append(el)
        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.line_spacing = 1.0
        return self.tab

    def _cell(self, cell, text, size, bold=False, center=False):
        cell.text = ""
        p = cell.paragraphs[0]
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
        for j, line in enumerate(text.split("\n")):
            if j:
                p = cell.add_paragraph()
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.line_spacing = 1.0
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
            self._rich(p, line)
            for r in p.runs:
                r.font.size = Pt(size)
                r.bold = r.bold or bold

    def code(self, text, size=10):
        for line in text.rstrip("\n").split("\n"):
            p = self.doc.add_paragraph()
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.0
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(line or " ")
            r.font.name = "Courier New"
            r.font.size = Pt(size)
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "Courier New")

    def formula(self, text, number):
        t = self.doc.add_table(rows=1, cols=2)
        left, right = t.rows[0].cells
        left.width, right.width = Cm(15), Cm(2)
        self._cell(left, text, 14, center=True)
        self._cell(right, f"({number})", 14)
        right.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT

    def header_block(self, goal, tasks):
        self.heading(f"Лабораторная работа № {self.number}")
        self.para(f"**Тема:** {self.theme}.")
        self.para(f"**Цель:** {goal}")
        self.para("**Задание:**")
        self.numbered(tasks)
        self.para(f"**Индивидуальная тема на создание ИС:** «{TOPIC}».")

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def save(self, path):
        self.doc.save(path)
