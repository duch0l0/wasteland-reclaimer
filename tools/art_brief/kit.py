# Набор для режиссёрских экспликаций (docs/art/*.docx): заголовки, абзацы с **жирным**, списки,
# карточки персонажей, пометки, таблицы, палитра. Запуск — tools/art_brief/build_city.py.
import re
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RUST = RGBColor(0x8A, 0x3B, 0x12)
INK = RGBColor(0x2B, 0x25, 0x20)
GREY = RGBColor(0x6B, 0x60, 0x55)
BODY = "Calibri"
HEAD = "Cambria"
W = 17.0  # ширина текста, см (A4 минус поля 2 см)


def _fonts(obj, name):
    obj.font.name = name
    el = obj.element if hasattr(obj, "element") else obj._element
    rpr = el.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(k), name)


def shade(cell, hexfill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexfill)
    tcpr.append(shd)


def cell_margins(table, top=80, bottom=80, left=120, right=120):
    m = OxmlElement("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{k}")
        e.set(qn("w:w"), str(v))
        e.set(qn("w:type"), "dxa")
        m.append(e)
    table._tbl.tblPr.append(m)


def borders(table, color="C9B79C", sz=4):
    b = OxmlElement("w:tblBorders")
    for k in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{k}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:color"), color)
        b.append(e)
    table._tbl.tblPr.append(b)


def no_split(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def fix_widths(table, widths_cm):
    """Жёсткая сетка: tblW, tblLayout fixed, gridCol и ширина каждой ячейки (dxa) — иначе LibreOffice
    сжимает таблицу до половины страницы."""
    dx = [int(w * 567) for w in widths_cm]
    tbl = table._tbl
    tblpr = tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout"):
        for e in tblpr.findall(qn(tag)):
            tblpr.remove(e)
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(sum(dx)))
    tw.set(qn("w:type"), "dxa")
    tblpr.append(tw)
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblpr.append(lay)
    for gc, w in zip(tbl.tblGrid.findall(qn("w:gridCol")), dx):
        gc.set(qn("w:w"), str(w))
    for row in table.rows:
        i = 0
        for tc in row._tr.findall(qn("w:tc")):
            pr = tc.get_or_add_tcPr()
            span = pr.find(qn("w:gridSpan"))
            n = int(span.get(qn("w:val"))) if span is not None else 1
            for e in pr.findall(qn("w:tcW")):
                pr.remove(e)
            w = OxmlElement("w:tcW")
            w.set(qn("w:w"), str(sum(dx[i:i + n])))
            w.set(qn("w:type"), "dxa")
            pr.insert(0, w)
            i += n


class Doc:
    def __init__(self, footer="экспликация для художников"):
        d = self.d = Document()
        s = d.sections[0]
        s.page_width, s.page_height = Cm(21.0), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2.0)
        s.top_margin, s.bottom_margin = Cm(2.0), Cm(2.0)
        st = d.styles["Normal"]
        _fonts(st, BODY)
        st.font.size = Pt(11)
        st.font.color.rgb = INK
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.line_spacing = 1.12
        for lvl, size, before, after in ((1, 20, 18, 8), (2, 14.5, 14, 5), (3, 12, 10, 3)):
            h = d.styles[f"Heading {lvl}"]
            _fonts(h, HEAD)
            h.font.size = Pt(size)
            h.font.bold = True
            h.font.italic = False
            h.font.color.rgb = RUST if lvl < 3 else INK
            pf = h.paragraph_format
            pf.space_before, pf.space_after, pf.keep_with_next = Pt(before), Pt(after), True
        lb = d.styles["List Bullet"]
        _fonts(lb, BODY)
        lb.font.size = Pt(11)
        lb.paragraph_format.space_after = Pt(3)
        self.footer_p = s.footer.paragraphs[0]
        self.footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def set_footer(self, city):
        fp = self.footer_p
        r = fp.add_run(f"{city} · экспликация для художников · стр. ")
        r.font.size, r.font.color.rgb = Pt(8.5), GREY
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), "PAGE")
        rr = OxmlElement("w:r")
        rpr = OxmlElement("w:rPr")
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), "17")
        rpr.append(sz)
        rr.append(rpr)
        t = OxmlElement("w:t")
        t.text = "1"
        rr.append(t)
        fld.append(rr)
        fp._p.append(fld)

    # --- текст
    def runs(self, p, text, size=None, color=None, italic=False):
        for i, chunk in enumerate(re.split(r"\*\*", text)):
            if not chunk:
                continue
            r = p.add_run(chunk)
            r.bold = i % 2 == 1
            r.italic = italic
            if size:
                r.font.size = Pt(size)
            if color is not None:
                r.font.color.rgb = color
        return p

    def h1(self, t, newpage=True):
        # разрыв — свойством заголовка, а не пустым абзацем: абзац-разрыв, упавший на новую страницу,
        # давал пустую страницу, когда предыдущая была заполнена до конца
        if newpage:
            # пустой абзац-отступ после последней таблицы раздела тоже может упасть на свою страницу
            body = self.d.element.body
            last = [e for e in body if e.tag != qn("w:sectPr")][-1:]
            if last and last[0].tag == qn("w:p") and not "".join(last[0].itertext()).strip():
                body.remove(last[0])
        h = self.d.add_heading(t, 1)
        h.paragraph_format.page_break_before = newpage

    def h2(self, t):
        self.d.add_heading(t, 2)

    def h3(self, t):
        self.d.add_heading(t, 3)

    def p(self, t, italic=False, color=None, size=None, after=None, align=None):
        p = self.runs(self.d.add_paragraph(), t, size=size, color=color, italic=italic)
        if after is not None:
            p.paragraph_format.space_after = Pt(after)
        if align is not None:
            p.alignment = align
        return p

    def ps(self, *ts):
        for t in ts:
            self.p(t)

    def bl(self, *items):
        for t in items:
            self.runs(self.d.add_paragraph(style="List Bullet"), t)

    def brk(self):
        p = self.d.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.add_run().add_break(WD_BREAK.PAGE)

    def _gap(self, pt=2):
        self.d.add_paragraph().paragraph_format.space_after = Pt(pt)

    # --- блоки
    def note(self, t, label="Режиссёрская пометка"):
        tb = self.d.add_table(rows=1, cols=1)
        tb.alignment = WD_TABLE_ALIGNMENT.CENTER
        borders(tb, "D8A373", 6)
        cell_margins(tb, 110, 110, 180, 180)
        c = tb.rows[0].cells[0]
        shade(c, "FBF1E4")
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(label.upper() + "  ")
        r.bold, r.font.size, r.font.color.rgb = True, Pt(8.5), RUST
        self.runs(p, t, size=10.5, italic=True)
        fix_widths(tb, [W])
        self._gap()

    def table(self, head, rows, widths, head_fill="5A3A22", zebra="F6EFE4", size=10):
        tb = self.d.add_table(rows=1 + len(rows), cols=len(head))
        tb.alignment = WD_TABLE_ALIGNMENT.CENTER
        borders(tb)
        cell_margins(tb)
        for j, h in enumerate(head):
            c = tb.rows[0].cells[j]
            shade(c, head_fill)
            r = c.paragraphs[0].add_run(h)
            r.bold, r.font.size, r.font.color.rgb = True, Pt(size), RGBColor(0xFF, 0xF8, 0xEE)
        for i, row in enumerate(rows):
            no_split(tb.rows[i + 1])
            for j, v in enumerate(row):
                c = tb.rows[i + 1].cells[j]
                if i % 2 == 1:
                    shade(c, zebra)
                p = c.paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                self.runs(p, v, size=size)
        fix_widths(tb, widths)
        self._gap()
        return tb

    def card(self, name, sub, rows, fill="EADBC4"):
        """Карточка персонажа: имя-плашка и строки «метка — текст»."""
        tb = self.d.add_table(rows=1 + len(rows), cols=2)
        tb.alignment = WD_TABLE_ALIGNMENT.CENTER
        borders(tb, "B79C7A", 4)
        cell_margins(tb, 70, 70, 130, 130)
        top = tb.rows[0].cells[0].merge(tb.rows[0].cells[1])
        shade(top, "5A3A22")
        p = top.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(name)
        r.bold, r.font.size, r.font.color.rgb = True, Pt(12.5), RGBColor(0xFF, 0xF4, 0xE2)
        _fonts(r, HEAD)
        if sub:
            r = p.add_run("   " + sub)
            r.italic, r.font.size, r.font.color.rgb = True, Pt(9.5), RGBColor(0xE9, 0xD3, 0xB5)
        no_split(tb.rows[0])
        for i, (k, v) in enumerate(rows):
            a, b = tb.rows[i + 1].cells
            shade(a, fill)
            pa = a.paragraphs[0]
            pa.paragraph_format.space_after = Pt(0)
            ra = pa.add_run(k)
            ra.bold, ra.font.size, ra.font.color.rgb = True, Pt(9.5), INK
            pb = b.paragraphs[0]
            pb.paragraph_format.space_after = Pt(0)
            self.runs(pb, v, size=10)
        fix_widths(tb, [3.6, W - 3.6])
        self._gap(4)

    def swatches(self, items):
        """Палитра: цветная плашка | название | где."""
        tb = self.d.add_table(rows=len(items), cols=3)
        tb.alignment = WD_TABLE_ALIGNMENT.CENTER
        borders(tb)
        cell_margins(tb)
        for i, (hexc, name, where) in enumerate(items):
            a, b, c = tb.rows[i].cells
            shade(a, hexc)
            ra = a.paragraphs[0].add_run("#" + hexc)
            light = int(hexc[0:2], 16) * 0.3 + int(hexc[2:4], 16) * 0.59 + int(hexc[4:6], 16) * 0.11 > 140
            ra.font.size = Pt(8)
            ra.font.color.rgb = INK if light else RGBColor(0xFF, 0xFF, 0xFF)
            for cell, txt, bold in ((b, name, True), (c, where, False)):
                pp = cell.paragraphs[0]
                pp.paragraph_format.space_after = Pt(0)
                rr = pp.add_run(txt)
                rr.bold, rr.font.size = bold, Pt(10)
        fix_widths(tb, [2.2, 4.6, W - 6.8])
        self._gap()

    def save(self, path):
        self.d.save(path)


def cover(D, city, sub, line1, line2, toc):
    D.set_footer(city)
    A = WD_ALIGN_PARAGRAPH
    for _ in range(6):
        D.p("", after=0)
    D.p("WASTELAND RECLAIMER", size=11, color=GREY, align=A.CENTER, after=4)
    p = D.p(city.upper(), size=36, color=RUST, align=A.CENTER, after=2)
    p.runs[0].bold = True
    D.p(sub, size=14, align=A.CENTER, italic=True, after=30)
    D.p("Режиссёрская экспликация для художников:", size=12, align=A.CENTER, after=2)
    D.p(line1, size=12, align=A.CENTER, after=60)
    D.p(line2, size=10, color=GREY, align=A.CENTER, after=2)
    D.h1("Как читать этот документ")
    D.ps("Это разговор режиссёра с художниками: что это за место, чем оно пахнет, кто в нём живёт и почему "
         "всё стоит там, где стоит. События, планировка и вещи взяты из игры — из сюжета, реплик, карт и "
         "терминалов. Координат нет: художнику нужен образ, а не клетка.",
         "Внешность в данных игры почти не прописана. Там, где лицо, одежда или возраст выведены из биографии "
         "и реплик, стоит пометка **«предложение»**; без пометки — факт из игры. Общие правила стиля — в "
         "документе «Пятнадцатая», раздел 12.")
    D.h3("Содержание")
    D.bl(*toc)
