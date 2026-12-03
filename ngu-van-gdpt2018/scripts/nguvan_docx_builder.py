# -*- coding: utf-8 -*-
"""
Động cơ xuất file Word (.docx) chuẩn giáo viên Ngữ văn GDPT 2018 (v4.1 - Chuẩn Công văn 6462/SGDĐT-GDMNPT & Bộ KNTT).
Hỗ trợ xuất đồng thời hoặc riêng lẻ 4 file chuẩn từ 1 file JSON đầu vào:
  1. --output-exam-hdc     : Ma trận (hỗ trợ chuẩn Trường 8 cột và chuẩn Sở CV 6462 11 cột) & Đặc tả + Đề (A/B) + HDC 5 mục a-đ
  2. --output-clean-sample : File Bài viết mẫu SẠCH giàu cảm xúc gửi học sinh (hỗ trợ Phân hóa 2 mức Cơ bản & Nâng cao + gạch chân Tiếng Việt)
  3. --output-analysis     : File Phân tích đối chiếu bước ăn điểm bám sát 30 công thức trong bộ nhớ
  4. --output-de-cuong     : File Đề cương ôn tập 4 phần (Đọc hiểu - Tiếng Việt - Viết - Bộ đề tự luận hoàn toàn kèm gợi ý)

Hỗ trợ đầy đủ 7 kiểu trình bày ngữ liệu & đa phương thức:
  - song_that_luc_bat : Thơ song thất lục bát (chu kì 4 dòng: 7 - 7 - 6 - 8 thụt lề chuẩn SGK)
  - luc_bat           : Thơ lục bát (thụt lề câu 6 - câu 8 chuẩn mực)
  - duong_luat        : Thơ Đường luật thất ngôn bát cú / tứ tuyệt (thụt đều trang trọng)
  - poem              : Thơ 4 chữ, 5 chữ, 6-7-8 chữ, thơ tự do
  - drama             : Văn bản Kịch / Bi kịch / Hài kịch (tên nhân vật in hoa đậm + chỉ dẫn sân khấu in nghiêng)
  - prose             : Văn bản Truyện truyền kì / Truyện ngắn / Lịch sử / Tùy bút / Nghị luận
  - info_text         : Văn bản Thông tin đa phương thức (Sapo, đề mục con, hộp đồ họa thông tin info_box, bảng số liệu data_table)

Hỗ trợ 5 khung cấu trúc đề 100% Tự luận linh hoạt (mặc định không Trắc nghiệm cho Khối 6, 7, 8, 9 & 12):
  - 100% Tự luận thuận (Đọc hiểu Văn học -> Đoạn NLVH -> Bài NLXH hoặc Bài tự sự/biểu cảm/thuyết minh Lớp 6-8)
  - 100% Tự luận bắt chéo Đảo trục chuẩn CV 6462 (Đọc hiểu NLXH/Thông tin -> Đoạn NLXH -> Bài NLVH in kèm tác phẩm)
  - Tích hợp Thực hành Tiếng Việt & Gạch chân + chú thích trong Đoạn văn
  - Đề cương ôn tập 4 phần chuẩn THCS
  - Cặp Đề Độc Lập Song Song Đề A / Đề B & Đề Học sinh giỏi thang 20 điểm
"""

import argparse
import json
import os
import re
import docx
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

INLINE_TAG_RE = re.compile(r"(\[\[(?:u|b|i)\]\].*?\[\[/(?:u|b|i)\]\])", re.DOTALL)


def set_font(run, size=13, bold=False, italic=False, underline=False, color=None):
    run.font.name = "Times New Roman"
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        rFonts.set(qn(f"w:{attr}"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.underline = underline
    if color is not None:
        run.font.color.rgb = RGBColor(*color)


def add_rich_runs(p, text, size=13, bold=False, italic=False):
    """Hỗ trợ thẻ [[u]]...[[/u]] (gạch chân Tiếng Việt), [[b]]...[[/b]], [[i]]...[[/i]] ngay trong dòng văn."""
    if "[[" not in text:
        set_font(p.add_run(text), size=size, bold=bold, italic=italic)
        return
    parts = INLINE_TAG_RE.split(text)
    for part in parts:
        if not part:
            continue
        if part.startswith("[[u]]") and part.endswith("[[/u]]"):
            set_font(p.add_run(part[5:-6]), size=size, bold=bold, italic=italic, underline=True)
        elif part.startswith("[[b]]") and part.endswith("[[/b]]"):
            set_font(p.add_run(part[5:-6]), size=size, bold=True, italic=italic)
        elif part.startswith("[[i]]") and part.endswith("[[/i]]"):
            set_font(p.add_run(part[5:-6]), size=size, bold=bold, italic=True)
        else:
            set_font(p.add_run(part), size=size, bold=bold, italic=italic)


def add_para(doc, text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=13,
             bold=False, italic=False, space_before=0, space_after=4,
             line_spacing=1.15, first_line_indent=0, left_indent=0,
             keep_with_next=False):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    if keep_with_next:
        pf.keep_with_next = True
    if first_line_indent:
        pf.first_line_indent = Cm(first_line_indent)
    if left_indent:
        pf.left_indent = Cm(left_indent)
    if text:
        add_rich_runs(p, text, size=size, bold=bold, italic=italic)
    return p


def add_cell_para(cell, text="", align=WD_ALIGN_PARAGRAPH.LEFT, size=12,
                  bold=False, italic=False, space_before=0.5, space_after=1.5,
                  line_spacing=1.12, left_indent=0, use_first_para=False,
                  keep_with_next=False):
    if use_first_para and len(cell.paragraphs) == 1 and not cell.paragraphs[0].text:
        p = cell.paragraphs[0]
    else:
        p = cell.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    if keep_with_next:
        pf.keep_with_next = True
    if left_indent:
        pf.left_indent = Cm(left_indent)
    if text:
        add_rich_runs(p, text, size=size, bold=bold, italic=italic)
    return p


def set_cell_margins(cell, top=55, bottom=55, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcMar")):
        tcPr.remove(old)
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def remove_table_borders(table):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    tblPr.append(parse_xml(f"""
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>
            <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>
            <w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>
            <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>
            <w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>
            <w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>
        </w:tblBorders>
    """))


def enforce_grid_borders(table):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    tblPr.append(parse_xml(f"""
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            <w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>
        </w:tblBorders>
    """))
    for tc in table._tbl.iter(qn("w:tc")):
        tcPr = tc.get_or_add_tcPr()
        for old in tcPr.findall(qn("w:tcBorders")):
            tcPr.remove(old)
        tcPr.append(parse_xml(f"""
            <w:tcBorders {nsdecls("w")}>
                <w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>
                <w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>
                <w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>
                <w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>
            </w:tcBorders>
        """))


def set_row_header(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def set_row_cant_split(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def set_cell_shading(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def cm_to_dxa(cm_val):
    return int(round(cm_val * 566.929))


def set_col_widths(table, widths_cm):
    table.autofit = False
    total_dxa = sum(cm_to_dxa(w) for w in widths_cm)
    tblPr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout"):
        for old in tblPr.findall(qn(tag)):
            tblPr.remove(old)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)
    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

    tblGrid = table._tbl.tblGrid
    if tblGrid is not None:
        for child in list(tblGrid):
            tblGrid.remove(child)
        for w in widths_cm:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(cm_to_dxa(w)))
            tblGrid.append(gc)

    for tr in table._tbl.findall(qn("w:tr")):
        col_idx = 0
        for tc in tr.findall(qn("w:tc")):
            tcPr = tc.get_or_add_tcPr()
            gs = tcPr.find(qn("w:gridSpan"))
            span = int(gs.get(qn("w:val"))) if gs is not None else 1
            w_dxa = sum(cm_to_dxa(widths_cm[c]) for c in range(col_idx, min(col_idx + span, len(widths_cm))))
            for old in tcPr.findall(qn("w:tcW")):
                tcPr.remove(old)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(w_dxa))
            tcW.set(qn("w:type"), "dxa")
            tcPr.append(tcW)
            col_idx += span


def init_doc():
    doc = docx.Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.5)
    sec.bottom_margin = Cm(1.5)
    sec.left_margin = Cm(2.2)
    sec.right_margin = Cm(1.8)
    footer = sec.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run("Trang "), size=11, italic=True)
    fldSimple = OxmlElement("w:fldSimple")
    fldSimple.set(qn("w:instr"), "PAGE")
    p._p.append(fldSimple)
    doc.styles["Normal"].font.name = "Times New Roman"
    doc.styles["Normal"].font.size = Pt(13)
    return doc


def insert_clean_page_break(doc):
    p_brk = doc.add_paragraph()
    p_brk.paragraph_format.space_before = Pt(0)
    p_brk.paragraph_format.space_after = Pt(0)
    p_brk.paragraph_format.line_spacing = Pt(1)
    p_brk.paragraph_format.page_break_before = True
    set_font(p_brk.add_run(""), size=1)


def render_passage_block(doc, passage):
    """Dựng khối ngữ liệu (hỗ trợ 7 thể loại & yếu tố phi ngôn ngữ info_box / data_table)."""
    if not passage:
        return
    if passage.get("title"):
        add_para(doc, passage["title"], align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, space_before=2, space_after=2, keep_with_next=True)
    if passage.get("epigraph"):
        add_para(doc, passage["epigraph"], align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, italic=True, space_before=0, space_after=3.5, keep_with_next=True)
    if passage.get("sapo"):
        add_para(doc, passage["sapo"], align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12.5, bold=True, italic=True, first_line_indent=0.8, space_after=4)

    ptype = passage.get("type", "prose")
    lines = passage.get("lines", [])

    if ptype == "song_that_luc_bat":
        stlb_indents = {0: 3.8, 1: 3.8, 2: 4.2, 3: 3.4}
        verse_idx = int(passage.get("start_mod", 0))
        for ln in lines:
            if not str(ln).strip():
                add_para(doc, "", space_before=0, space_after=2, line_spacing=0.5)
                continue
            indent = stlb_indents[verse_idx % 4]
            verse_idx += 1
            add_para(doc, str(ln), align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, italic=True, space_after=0.5, line_spacing=1.08, left_indent=indent)
    elif ptype == "luc_bat":
        verse_idx = 0
        for ln in lines:
            if not str(ln).strip():
                add_para(doc, "", space_before=0, space_after=2, line_spacing=0.5)
                continue
            indent = 4.0 if verse_idx % 2 == 0 else 3.4
            verse_idx += 1
            add_para(doc, str(ln), align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, italic=True, space_after=0.5, line_spacing=1.08, left_indent=indent)
    elif ptype == "duong_luat":
        l_ind = passage.get("left_indent", 4.3)
        for ln in lines:
            if not str(ln).strip():
                add_para(doc, "", space_before=0, space_after=2, line_spacing=0.5)
            else:
                add_para(doc, str(ln), align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, italic=True, space_after=1.0, line_spacing=1.12, left_indent=l_ind)
    elif ptype == "poem":
        l_ind = passage.get("left_indent", 3.6)
        for ln in lines:
            if not str(ln).strip():
                add_para(doc, "", space_before=0, space_after=2, line_spacing=0.5)
            else:
                add_para(doc, str(ln), align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, italic=True, space_after=0.5, line_spacing=1.05, left_indent=l_ind)
    elif ptype == "drama":
        for item in lines:
            if isinstance(item, dict):
                if item.get("stage_only"):
                    add_para(doc, item["stage_only"], align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12, italic=True, first_line_indent=0.8, space_after=2.5)
                else:
                    p = add_para(doc, "", align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_indent=0.8, space_after=2.5, line_spacing=1.12)
                    if item.get("speaker"):
                        set_font(p.add_run(item["speaker"] + " "), size=12.5, bold=True)
                    if item.get("stage"):
                        set_font(p.add_run(item["stage"] + " "), size=12, italic=True)
                    set_font(p.add_run(": " + item.get("speech", "") if item.get("speaker") else item.get("speech", "")), size=12.5)
            else:
                add_para(doc, str(item), align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12.5, first_line_indent=0.8, space_after=2.5, line_spacing=1.12)
    elif ptype == "info_text":
        for item in lines:
            if isinstance(item, dict):
                if item.get("subheading"):
                    add_para(doc, item["subheading"], align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, bold=True, space_before=3, space_after=2, keep_with_next=True)
                elif item.get("info_box"):
                    bx = item["info_box"]
                    btbl = doc.add_table(rows=1, cols=1)
                    btbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                    set_row_cant_split(btbl.rows[0])
                    c = btbl.rows[0].cells[0]
                    set_cell_shading(c, "F4F6F8")
                    set_cell_margins(c, top=65, bottom=65, left=110, right=110)
                    first_flag = True
                    if bx.get("title"):
                        add_cell_para(c, bx["title"], align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, bold=True, space_after=2, use_first_para=True)
                        first_flag = False
                    for b_ln in bx.get("bullets", []):
                        add_cell_para(c, b_ln, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=11.5, space_after=1.5, use_first_para=first_flag)
                        first_flag = False
                    enforce_grid_borders(btbl)
                    set_col_widths(btbl, [15.6])
                    add_para(doc, "", space_before=0, space_after=2, line_spacing=0.4)
                elif item.get("data_table"):
                    dt = item["data_table"]
                    if dt.get("caption"):
                        add_para(doc, dt["caption"], align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, bold=True, italic=True, space_before=2, space_after=2, keep_with_next=True)
                    headers = dt.get("headers", [])
                    ncols = len(headers)
                    dtbl = doc.add_table(rows=1, cols=ncols)
                    dtbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                    set_row_header(dtbl.rows[0])
                    set_row_cant_split(dtbl.rows[0])
                    for ci, htxt in enumerate(headers):
                        cell = dtbl.rows[0].cells[ci]
                        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                        set_cell_shading(cell, "EFEFEF")
                        set_cell_margins(cell, top=45, bottom=45, left=60, right=60)
                        add_cell_para(cell, htxt, align=WD_ALIGN_PARAGRAPH.CENTER, size=11, bold=True, space_after=0, use_first_para=True)
                    for rvals in dt.get("rows", []):
                        r = dtbl.add_row()
                        set_row_cant_split(r)
                        for ci, val in enumerate(rvals):
                            cell = r.cells[ci]
                            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                            set_cell_margins(cell, top=42, bottom=42, left=60, right=60)
                            al = WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.CENTER
                            add_cell_para(cell, str(val), align=al, size=11, space_after=0, use_first_para=True)
                    enforce_grid_borders(dtbl)
                    widths = dt.get("widths") or [round(15.6 / max(ncols, 1), 2)] * ncols
                    set_col_widths(dtbl, widths)
                    add_para(doc, "", space_before=0, space_after=2, line_spacing=0.4)
                else:
                    add_para(doc, item.get("text", ""), align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12.5, first_line_indent=0.8, space_after=2.5, line_spacing=1.12)
            else:
                add_para(doc, str(item), align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12.5, first_line_indent=0.8, space_after=2.5, line_spacing=1.12)
    else:
        for ln in lines:
            add_para(doc, str(ln), align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12.5, first_line_indent=0.8, space_after=2.5, line_spacing=1.12)

    if passage.get("source"):
        add_para(doc, passage["source"], align=WD_ALIGN_PARAGRAPH.RIGHT, size=12, italic=True, space_before=2, space_after=3)
    if passage.get("footnote"):
        p_n = add_para(doc, "", align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=11.5, space_after=3, line_spacing=1.1)
        set_font(p_n.add_run("* Chú thích: "), size=11.5, bold=True, italic=True)
        set_font(p_n.add_run(passage["footnote"]), size=11.5, italic=True)


def render_mcq_list(doc, mcq_questions):
    for q in mcq_questions:
        opts = q.get("options", [])
        p = add_para(doc, "", align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=2, space_after=1, line_spacing=1.12, keep_with_next=bool(opts))
        set_font(p.add_run(q["label"] + " "), size=12.5, bold=True)
        set_font(p.add_run(q["prompt"]), size=12.5)
        if not opts:
            continue
        max_len = max(len(o) for o in opts)
        if len(opts) == 4 and max_len <= 18:
            otbl = doc.add_table(rows=1, cols=4)
            otbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            remove_table_borders(otbl)
            set_row_cant_split(otbl.rows[0])
            for i, opt in enumerate(opts):
                c = otbl.rows[0].cells[i]
                set_cell_margins(c, top=15, bottom=20, left=40, right=40)
                add_cell_para(c, opt, align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, space_after=0, use_first_para=True)
            set_col_widths(otbl, [4.25, 4.25, 4.25, 4.25])
        elif len(opts) == 4 and max_len <= 44:
            otbl = doc.add_table(rows=2, cols=2)
            otbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            remove_table_borders(otbl)
            for r_i in range(2):
                set_row_cant_split(otbl.rows[r_i])
                for c_i in range(2):
                    c = otbl.rows[r_i].cells[c_i]
                    set_cell_margins(c, top=15, bottom=18, left=40, right=40)
                    add_cell_para(c, opts[r_i * 2 + c_i], align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, space_after=0, use_first_para=True, keep_with_next=(r_i == 0))
            set_col_widths(otbl, [8.5, 8.5])
        else:
            for o_i, opt in enumerate(opts):
                add_para(doc, opt, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12.5, left_indent=0.6, space_before=0.5, space_after=1.0, line_spacing=1.1, keep_with_next=(o_i < len(opts) - 1))


def render_matrix_and_spec(doc, mdata):
    add_para(doc, mdata.get("title", "MA TRẬN VÀ BẢN ĐẶC TẢ ĐỀ KIỂM TRA"), align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, space_after=2)
    if mdata.get("subtitle"):
        add_para(doc, mdata["subtitle"], align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=2)
    if mdata.get("duration_note"):
        add_para(doc, mdata["duration_note"], align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, italic=True, space_after=6)

    add_para(doc, "1. Khung ma trận đề kiểm tra", align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, bold=True, space_after=4, keep_with_next=True)

    has_mcq = bool(mdata.get("has_mcq", False))
    matrix_style = mdata.get("matrix_style", "standard")
    if matrix_style == "cv6462" and not has_mcq:
        # Khung Ma trận chuẩn Công văn 6462/SGDĐT-GDMNPT (11 cột = 17,0 cm, tổng 22,5% NB - 35% TH - 42,5% VD)
        m_widths = [0.75, 2.25, 2.0, 1.35, 1.4, 1.4, 1.4, 1.5, 1.5, 1.8, 1.65]
        mtbl = doc.add_table(rows=3, cols=11)
        mtbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        for r_i in (0, 1, 2):
            set_row_header(mtbl.rows[r_i])
            set_row_cant_split(mtbl.rows[r_i])
        for col_m in (0, 1, 2, 3, 10):
            mtbl.cell(0, col_m).merge(mtbl.cell(2, col_m))
        mtbl.cell(0, 4).merge(mtbl.cell(0, 6))
        mtbl.cell(0, 7).merge(mtbl.cell(0, 9))
        mtbl.cell(1, 4).merge(mtbl.cell(1, 6))
        mtbl.cell(1, 7).merge(mtbl.cell(1, 9))

        hdr_6462 = [
            (0, 0, "TT"), (0, 1, "Thành phần\nnăng lực"), (0, 2, "Mạch\nnội dung"), (0, 3, "Câu"),
            (0, 4, "NĂNG LỰC ĐỌC"), (0, 7, "NĂNG LỰC VIẾT"), (0, 10, "Tỉ lệ"),
            (1, 4, "CẤP ĐỘ TƯ DUY"), (1, 7, "CẤP ĐỘ TƯ DUY"),
            (2, 4, "Nhận biết"), (2, 5, "Thông hiểu"), (2, 6, "Vận dụng"),
            (2, 7, "Nhận biết"), (2, 8, "Thông hiểu"), (2, 9, "Vận dụng"),
        ]
        for r_i, c_i, txt in hdr_6462:
            cell = mtbl.cell(r_i, c_i)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, "EFEFEF")
            set_cell_margins(cell, top=42, bottom=42, left=30, right=30)
            add_cell_para(cell, txt, align=WD_ALIGN_PARAGRAPH.CENTER, size=10, bold=True, space_after=0, use_first_para=True)

        cv_rows = mdata.get("cv6462_rows") or [
            ["I.", "Đọc hiểu\nvăn bản", mdata.get("doc_mach_noi_dung", "Văn bản\nđọc hiểu"), "Câu 1", "5,0%", "", "", "", "", "", "40%"],
            ["", "", "", "Câu 2", "5,0%", "", "", "", "", "", ""],
            ["", "", "", "Câu 3", "", "10%", "", "", "", "", ""],
            ["", "", "", "Câu 4", "", "10%", "", "", "", "", ""],
            ["", "", "", "Câu 5", "", "", "10%", "", "", "", ""],
            ["II.", "Viết", mdata.get("viet_doan_label", "Đoạn"), "Câu 1", "", "", "", "5,0%", "5,0%", "10,0%", "20%"],
            ["", "", mdata.get("viet_bai_label", "Bài"), "Câu 2", "", "", "", "7,5%", "10,0%", "22,5%", "40%"],
        ]
        start_body = len(mtbl.rows)
        for rvals in cv_rows:
            row = mtbl.add_row()
            set_row_cant_split(row)
            for ci, val in enumerate(rvals):
                cell = row.cells[ci]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                set_cell_margins(cell, top=42, bottom=42, left=30, right=30)
                add_cell_para(cell, str(val), align=WD_ALIGN_PARAGRAPH.CENTER, size=10, bold=(ci in (0, 1, 10)), space_after=0, use_first_para=True)
        # Gộp dọc nhóm I (5 dòng Đọc hiểu) và nhóm II (2 dòng Viết) không lặp chữ ở ô con
        for mc in (0, 1, 2, 10):
            mtbl.cell(start_body, mc).merge(mtbl.cell(start_body + 4, mc))
            mtbl.cell(start_body, mc).vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        for mc in (0, 1):
            mtbl.cell(start_body + 5, mc).merge(mtbl.cell(start_body + 6, mc))
            mtbl.cell(start_body + 5, mc).vertical_alignment = WD_ALIGN_VERTICAL.CENTER

        # Dòng Tỉ lệ % từng cột
        r_pct = mtbl.add_row()
        set_row_cant_split(r_pct)
        r_pct.cells[0].merge(r_pct.cells[3])
        pct_vals = [(0, "Tỉ lệ %"), (4, "10,0%"), (5, "20,0%"), (6, "10%"), (7, "12,5%"), (8, "15,0%"), (9, "32,5%"), (10, "100%")]
        for ci, txt in pct_vals:
            c = r_pct.cells[ci]
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(c, "F7F7F7")
            set_cell_margins(c, top=42, bottom=42, left=30, right=30)
            add_cell_para(c, txt, align=WD_ALIGN_PARAGRAPH.CENTER, size=10, bold=True, space_after=0, use_first_para=True)

        # Dòng Tổng cộng (Đọc 40% - Viết 60% - Tổng 100%)
        r_tot = mtbl.add_row()
        set_row_cant_split(r_tot)
        r_tot.cells[0].merge(r_tot.cells[3])
        r_tot.cells[4].merge(r_tot.cells[6])
        r_tot.cells[7].merge(r_tot.cells[9])
        for ci, txt in [(0, "TỔNG ĐIỂM"), (4, "40% (22,5% NB chung)"), (7, "60% (35,0% TH | 42,5% VD)"), (10, "10,0đ (100%)")]:
            c = r_tot.cells[ci]
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(c, "EFEFEF")
            set_cell_margins(c, top=45, bottom=45, left=30, right=30)
            add_cell_para(c, txt, align=WD_ALIGN_PARAGRAPH.CENTER, size=10, bold=True, space_after=0, use_first_para=True)

        enforce_grid_borders(mtbl)
        set_col_widths(mtbl, m_widths)
    else:
        if not has_mcq:
            m_widths = [0.9, 1.8, 5.1, 1.9, 1.9, 1.9, 1.5, 2.0]
            mtbl = doc.add_table(rows=2, cols=8)
            mtbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            for r_i in (0, 1):
                set_row_header(mtbl.rows[r_i])
                set_row_cant_split(mtbl.rows[r_i])
            for col_m in (0, 1, 2, 6, 7):
                mtbl.cell(0, col_m).merge(mtbl.cell(1, col_m))
                set_cell_shading(mtbl.cell(1, col_m), "EFEFEF")
            mtbl.cell(0, 3).merge(mtbl.cell(0, 5))
            headers_cfg = [
                (0, 0, "TT"), (0, 1, "Kĩ năng"), (0, 2, "Nội dung / Đơn vị kiến thức"),
                (0, 3, "Mức độ đánh giá\n(Tự luận)"), (0, 6, "Tổng số câu"), (0, 7, "Tổng điểm\n(Tỉ lệ %)"),
                (1, 3, "Nhận biết"), (1, 4, "Thông hiểu"), (1, 5, "Vận dụng"),
            ]
        else:
            # Bảng ma trận kết hợp Trắc nghiệm (TN) + Tự luận (TL) chuẩn Thông tư 22 (10 cột = 17.0 cm)
            m_widths = [0.8, 1.6, 4.4, 1.35, 1.35, 1.35, 1.35, 1.6, 1.4, 1.8]
            mtbl = doc.add_table(rows=2, cols=10)
            mtbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            for r_i in (0, 1):
                set_row_header(mtbl.rows[r_i])
                set_row_cant_split(mtbl.rows[r_i])
            for col_m in (0, 1, 2, 8, 9):
                mtbl.cell(0, col_m).merge(mtbl.cell(1, col_m))
                set_cell_shading(mtbl.cell(1, col_m), "EFEFEF")
            mtbl.cell(0, 3).merge(mtbl.cell(0, 4))
            mtbl.cell(0, 5).merge(mtbl.cell(0, 6))
            headers_cfg = [
                (0, 0, "TT"), (0, 1, "Kĩ năng"), (0, 2, "Nội dung / Đơn vị kiến thức"),
                (0, 3, "Nhận biết"), (0, 5, "Thông hiểu"), (0, 7, "Vận dụng"),
                (0, 8, "Tổng\nsố câu"), (0, 9, "Tổng điểm\n(Tỉ lệ %)"),
                (1, 3, "TN"), (1, 4, "TL"), (1, 5, "TN"), (1, 6, "TL"), (1, 7, "TL"),
            ]

        for r_i, c_i, txt in headers_cfg:
            cell = mtbl.cell(r_i, c_i)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, "EFEFEF")
            set_cell_margins(cell, top=45, bottom=45, left=40, right=40)
            add_cell_para(cell, txt, align=WD_ALIGN_PARAGRAPH.CENTER, size=10.5 if has_mcq else 11, bold=True, space_after=0, use_first_para=True)

        matrix_rows = mdata.get("matrix_rows", [])
        prev_skill = None
        skill_start = None
        for rdata in matrix_rows:
            row = mtbl.add_row()
            set_row_cant_split(row)
            r_num = len(mtbl.rows) - 1
            skill = rdata[1]
            display_skill = "" if skill == prev_skill else skill
            for i, val in enumerate(rdata):
                txt = display_skill if i == 1 else val
                cell = row.cells[i]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                set_cell_margins(cell, top=50, bottom=50, left=45, right=45)
                al = WD_ALIGN_PARAGRAPH.LEFT if i == 2 else WD_ALIGN_PARAGRAPH.CENTER
                add_cell_para(cell, txt, align=al, size=10.5 if has_mcq else 11, bold=(i == 1), space_after=0, use_first_para=True)
            if skill == prev_skill and skill_start is not None:
                mtbl.cell(skill_start, 1).merge(mtbl.cell(r_num, 1))
                mtbl.cell(skill_start, 1).vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            else:
                prev_skill = skill
                skill_start = r_num

        for srow in mdata.get("matrix_summary", []):
            row = mtbl.add_row()
            set_row_cant_split(row)
            row.cells[0].merge(row.cells[2])
            if not has_mcq:
                label, nb, th, vd, tc, td = srow
                pairs = [(0, label), (3, nb), (4, th), (5, vd), (6, tc), (7, td)]
            else:
                label, nb_tn, nb_tl, th_tn, th_tl, vd_tl, tc, td = srow
                pairs = [(0, label), (3, nb_tn), (4, nb_tl), (5, th_tn), (6, th_tl), (7, vd_tl), (8, tc), (9, td)]
            for c_i, txt in pairs:
                cell = row.cells[c_i]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                set_cell_shading(cell, "F7F7F7")
                set_cell_margins(cell, top=48, bottom=48, left=40, right=40)
                add_cell_para(cell, txt, align=WD_ALIGN_PARAGRAPH.CENTER, size=10.5 if has_mcq else 11, bold=True, space_after=0, use_first_para=True)

        enforce_grid_borders(mtbl)
        set_col_widths(mtbl, m_widths)

    if mdata.get("matrix_note"):
        add_para(doc, mdata["matrix_note"], align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=10.5, italic=True, space_before=3, space_after=6)

    if mdata.get("spec_groups"):
        add_para(doc, "2. Bản đặc tả đề kiểm tra", align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, bold=True, space_before=2, space_after=4, keep_with_next=True)
        s_widths = [0.8, 1.7, 3.2, 1.9, 7.2, 2.2]
        stbl = doc.add_table(rows=1, cols=6)
        stbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_row_header(stbl.rows[0])
        set_row_cant_split(stbl.rows[0])
        for i, htxt in enumerate(["TT", "Kĩ năng", "Nội dung /\nĐơn vị kiến thức", "Mức độ\nđánh giá", "Yêu cầu cần đạt", "Số câu /\nĐiểm"]):
            cell = stbl.rows[0].cells[i]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, "EFEFEF")
            set_cell_margins(cell, top=50, bottom=50, left=50, right=50)
            add_cell_para(cell, htxt, align=WD_ALIGN_PARAGRAPH.CENTER, size=11, bold=True, space_after=0, use_first_para=True)

        for grp in mdata["spec_groups"]:
            start_r = len(stbl.rows)
            for l_idx, lvl in enumerate(grp["levels"]):
                row = stbl.add_row()
                set_row_cant_split(row)
                vals = [
                    (grp["tt"] if l_idx == 0 else "", WD_ALIGN_PARAGRAPH.CENTER, False),
                    (grp["skill"] if l_idx == 0 else "", WD_ALIGN_PARAGRAPH.CENTER, True),
                    (grp["content"] if l_idx == 0 else "", WD_ALIGN_PARAGRAPH.LEFT, False),
                    (lvl["level"], WD_ALIGN_PARAGRAPH.CENTER, True),
                    (lvl["yccd"], WD_ALIGN_PARAGRAPH.JUSTIFY, False),
                    (lvl["questions"], WD_ALIGN_PARAGRAPH.CENTER, False),
                ]
                for c_i, (txt, al, is_b) in enumerate(vals):
                    cell = row.cells[c_i]
                    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER if c_i != 4 else WD_ALIGN_VERTICAL.TOP
                    set_cell_margins(cell, top=48, bottom=48, left=50, right=50)
                    for ln_i, ln in enumerate(txt.split("\n")):
                        add_cell_para(cell, ln, align=al, size=10.5, bold=is_b, space_before=0, space_after=1, line_spacing=1.1, use_first_para=(ln_i == 0))
            end_r = len(stbl.rows) - 1
            if end_r > start_r:
                for mc in (0, 1, 2):
                    stbl.cell(start_r, mc).merge(stbl.cell(end_r, mc))
                    stbl.cell(start_r, mc).vertical_alignment = WD_ALIGN_VERTICAL.CENTER

        for lbl, detail, total_txt in mdata.get("spec_summary", []):
            row = stbl.add_row()
            set_row_cant_split(row)
            row.cells[0].merge(row.cells[3])
            for c_i, txt in [(0, lbl), (4, detail), (5, total_txt)]:
                cell = row.cells[c_i]
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                set_cell_shading(cell, "F7F7F7")
                set_cell_margins(cell, top=50, bottom=50, left=50, right=50)
                for ln_i, ln in enumerate(txt.split("\n")):
                    add_cell_para(cell, ln, align=WD_ALIGN_PARAGRAPH.CENTER, size=10.5, bold=True, space_after=0, use_first_para=(ln_i == 0))

        enforce_grid_borders(stbl)
        set_col_widths(stbl, s_widths)


def render_exam(doc, exam_data, start_new_page=False):
    if start_new_page:
        insert_clean_page_break(doc)

    meta = exam_data.get("header", {})
    hdr_tbl = doc.add_table(rows=1, cols=2)
    hdr_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    remove_table_borders(hdr_tbl)
    c_left, c_right = hdr_tbl.rows[0].cells
    set_cell_margins(c_left, top=0, bottom=30, left=0, right=30)
    set_cell_margins(c_right, top=0, bottom=30, left=30, right=0)

    add_cell_para(c_left, meta.get("school", "TRƯỜNG THCS ..............................."), align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=1, use_first_para=True)
    add_cell_para(c_left, meta.get("dept", "TỔ NGỮ VĂN"), align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=1)
    if meta.get("subtitle_left"):
        add_cell_para(c_left, meta["subtitle_left"], align=WD_ALIGN_PARAGRAPH.CENTER, size=12, italic=True, space_after=0)

    add_cell_para(c_right, meta.get("title", "ĐỀ KIỂM TRA ĐỊNH KÌ"), align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, space_after=1, use_first_para=True)
    add_cell_para(c_right, meta.get("school_year", "NĂM HỌC 2026 - 2027"), align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=1)
    add_cell_para(c_right, meta.get("subject", "Môn: Ngữ văn 9"), align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=1)
    add_cell_para(c_right, meta.get("duration", "Thời gian làm bài: 90 phút (không kể thời gian phát đề)"), align=WD_ALIGN_PARAGRAPH.CENTER, size=11, italic=True, space_after=0)
    set_col_widths(hdr_tbl, [6.7, 10.3])

    p_sep = add_para(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6)
    p_sep._p.get_or_add_pPr().append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="1" w:color="000000"/></w:pBdr>'))

    stlb_map = {0: 3.8, 1: 3.8, 2: 4.2, 3: 3.4}

    dh = exam_data.get("doc_hieu", {})
    if dh:
        add_para(doc, dh.get("heading", "I. PHẦN ĐỌC HIỂU (4,0 điểm)"), align=WD_ALIGN_PARAGRAPH.LEFT, size=13, bold=True, space_after=3, keep_with_next=True)
        if dh.get("lead"):
            add_para(doc, dh["lead"], align=WD_ALIGN_PARAGRAPH.LEFT, size=13, bold=True, space_after=4, keep_with_next=True)

        render_passage_block(doc, dh.get("passage"))

        if dh.get("mcq_questions"):
            if dh.get("mcq_sublead"):
                add_para(doc, dh["mcq_sublead"], align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, bold=True, italic=True, space_before=3, space_after=2, keep_with_next=True)
            render_mcq_list(doc, dh["mcq_questions"])

        if dh.get("tl_sublead"):
            add_para(doc, dh["tl_sublead"], align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, bold=True, italic=True, space_before=3, space_after=2, keep_with_next=True)

        for q in dh.get("questions", []):
            has_quotes = bool(q.get("quote_lines"))
            p = add_para(doc, "", align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=2.5, space_after=1.5, line_spacing=1.12, keep_with_next=has_quotes)
            set_font(p.add_run(q["label"] + " "), size=12.5, bold=True)
            add_rich_runs(p, q["prompt"], size=12.5)
            v_i = int(q.get("quote_start_mod", 0))
            for ql in q.get("quote_lines", []):
                if not ql.strip():
                    continue
                qtype = q.get("quote_type", "")
                if qtype == "song_that_luc_bat":
                    indent = stlb_map[v_i % 4]
                elif qtype == "luc_bat":
                    indent = 4.0 if v_i % 2 == 0 else 3.4
                elif qtype == "duong_luat":
                    indent = 4.3
                else:
                    indent = 3.6
                v_i += 1
                add_para(doc, ql, align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, italic=True, space_after=0.5, line_spacing=1.08, left_indent=indent)

    viet = exam_data.get("viet", {})
    if viet:
        add_para(doc, viet.get("heading", "II. PHẦN VIẾT (6,0 điểm)"), align=WD_ALIGN_PARAGRAPH.LEFT, size=13, bold=True, space_before=4, space_after=2, keep_with_next=True)
        for q in viet.get("questions", []):
            has_sub = bool(q.get("quote_lines") or q.get("passage"))
            p = add_para(doc, "", align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=2, space_after=1.5, line_spacing=1.12, keep_with_next=has_sub)
            set_font(p.add_run(q["label"] + " "), size=12.5, bold=True)
            add_rich_runs(p, q["prompt"], size=12.5)
            v_i = int(q.get("quote_start_mod", 0))
            for ql in q.get("quote_lines", []):
                if not ql.strip():
                    continue
                qtype = q.get("quote_type", "")
                if qtype == "song_that_luc_bat":
                    indent = stlb_map[v_i % 4]
                elif qtype == "luc_bat":
                    indent = 4.0 if v_i % 2 == 0 else 3.4
                elif qtype == "duong_luat":
                    indent = 4.3
                else:
                    indent = 3.6
                v_i += 1
                add_para(doc, ql, align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, italic=True, space_after=0.5, line_spacing=1.08, left_indent=indent)
            if q.get("quote_source"):
                add_para(doc, q["quote_source"], align=WD_ALIGN_PARAGRAPH.RIGHT, size=12, italic=True, space_before=1.5, space_after=2)
            # Hỗ trợ in kèm trọn vẹn văn bản Thơ / Truyện ngay trong Câu 2 Phần Viết (Khung đề Đảo trục!)
            if q.get("passage"):
                render_passage_block(doc, q["passage"])

    add_para(doc, "---------- HẾT ----------", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_before=4, space_after=1.5, keep_with_next=True)
    add_para(doc, exam_data.get("footer_note", "(Học sinh không được sử dụng tài liệu. Cán bộ coi kiểm tra không giải thích gì thêm.)"),
             align=WD_ALIGN_PARAGRAPH.CENTER, size=11, italic=True, space_after=0)


def render_rubric(doc, rubric_data, start_new_page=False):
    if start_new_page:
        insert_clean_page_break(doc)
    add_para(doc, rubric_data.get("title", "HƯỚNG DẪN CHẤM ĐỀ KIỂM TRA"), align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, space_after=2, keep_with_next=True)
    if rubric_data.get("subtitle"):
        add_para(doc, rubric_data["subtitle"], align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=5, keep_with_next=True)

    if rubric_data.get("general_rules"):
        add_para(doc, "A. YÊU CẦU CHUNG", align=WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=True, space_after=2, keep_with_next=True)
        for rule in rubric_data["general_rules"]:
            add_para(doc, f"- {rule}", align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12, space_after=1.5, left_indent=0.3)

    add_para(doc, "B. HƯỚNG DẪN CỤ THỂ", align=WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=True, space_before=4, space_after=3, keep_with_next=True)

    # Bảng đáp án nhanh Trắc nghiệm (nếu là đề kết hợp TN + TL)
    if rubric_data.get("mcq_answers"):
        mcq_ans = rubric_data["mcq_answers"]
        add_para(doc, rubric_data.get("mcq_heading", "1. Bảng đáp án Trắc nghiệm khách quan (mỗi câu đúng đạt 0,25 điểm):"),
                 align=WD_ALIGN_PARAGRAPH.LEFT, size=11.5, bold=True, italic=True, space_after=2, keep_with_next=True)
        ncols = len(mcq_ans[0])
        qtbl = doc.add_table(rows=2, cols=ncols)
        qtbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        for ri in (0, 1):
            set_row_cant_split(qtbl.rows[ri])
            for ci in range(ncols):
                c = qtbl.rows[ri].cells[ci]
                c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                if ri == 0:
                    set_cell_shading(c, "EFEFEF")
                set_cell_margins(c, top=40, bottom=40, left=40, right=40)
                add_cell_para(c, str(mcq_ans[ri][ci]), align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, bold=True, space_after=0, use_first_para=True)
        enforce_grid_borders(qtbl)
        set_col_widths(qtbl, [round(17.0 / ncols, 2)] * ncols)
        add_para(doc, "", space_before=0, space_after=3, line_spacing=0.4)

    tbl = doc.add_table(rows=1, cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_row_header(tbl.rows[0])
    set_row_cant_split(tbl.rows[0])
    for i, htxt in enumerate(["Phần / Câu", "Nội dung", "Điểm"]):
        c = tbl.rows[0].cells[i]
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(c, "EFEFEF")
        set_cell_margins(c, top=55, bottom=55, left=80, right=80)
        add_cell_para(c, htxt, align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, use_first_para=True)

    merge_groups = []
    cur_group_start = None
    cur_group_end = None

    for row_item in rubric_data.get("rows", []):
        row = tbl.add_row()
        r_idx = len(tbl.rows) - 1
        if row_item.get("cant_split", True):
            set_row_cant_split(row)
        if row_item.get("is_section"):
            if cur_group_start is not None and cur_group_end > cur_group_start:
                merge_groups.append((cur_group_start, cur_group_end))
            cur_group_start = cur_group_end = None
            row.cells[0].merge(row.cells[1])
            for c in (row.cells[0], row.cells[2]):
                c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                set_cell_shading(c, "F7F7F7")
                set_cell_margins(c, top=48, bottom=48, left=80, right=80)
            is_total_row = "TỔNG ĐIỂM" in row_item["label"].upper()
            add_cell_para(row.cells[0], row_item["label"], align=WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=True, use_first_para=True, keep_with_next=(not is_total_row))
            add_cell_para(row.cells[2], row_item["score"], align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, use_first_para=True, keep_with_next=(not is_total_row))
        else:
            lbl = row_item.get("label", "")
            if lbl:
                if cur_group_start is not None and cur_group_end > cur_group_start:
                    merge_groups.append((cur_group_start, cur_group_end))
                cur_group_start = cur_group_end = r_idx
            elif cur_group_start is not None:
                cur_group_end = r_idx

            c0, c1, c2 = row.cells
            for c in (c0, c1, c2):
                set_cell_margins(c, top=48, bottom=48, left=80, right=80)
                c.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            add_cell_para(c0, lbl, align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, use_first_para=True)
            lines = row_item.get("lines", [])
            for idx, ln in enumerate(lines):
                if isinstance(ln, dict):
                    add_cell_para(c1, ln["text"], align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=11.5,
                                  bold=ln.get("bold", False), italic=ln.get("italic", False),
                                  left_indent=ln.get("indent", 0), space_before=0.5, space_after=1.2,
                                  line_spacing=1.12, use_first_para=(idx == 0))
                else:
                    add_cell_para(c1, str(ln), align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=11.5,
                                  space_before=0.5, space_after=1.2, line_spacing=1.12, use_first_para=(idx == 0))
            if row_item.get("open_note"):
                add_cell_para(c1, f"({row_item['open_note']})", align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=11,
                              italic=True, space_before=1.5, space_after=1.0, line_spacing=1.1, use_first_para=(len(lines) == 0))
            add_cell_para(c2, row_item.get("score", ""), align=WD_ALIGN_PARAGRAPH.CENTER, size=12, use_first_para=True)

    if cur_group_start is not None and cur_group_end > cur_group_start:
        merge_groups.append((cur_group_start, cur_group_end))
    for sr, er in merge_groups:
        tbl.cell(sr, 0).merge(tbl.cell(er, 0))
        tbl.cell(sr, 0).vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    enforce_grid_borders(tbl)
    set_col_widths(tbl, [2.1, 13.3, 1.6])


def _render_sample_para_list(doc, paragraphs, tv_note=None, size=13, indent=1.0, line_spacing=1.2):
    for p_txt in paragraphs:
        is_bullet_line = p_txt.startswith("- ") or p_txt.startswith("+ ")
        if is_bullet_line:
            add_para(doc, p_txt, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=size, left_indent=0.4, space_after=2.5, line_spacing=line_spacing - 0.02)
        else:
            add_para(doc, p_txt, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=size, first_line_indent=indent, space_after=3.5, line_spacing=line_spacing)
    if tv_note:
        p_tv = add_para(doc, "", align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=size - 0.5, space_before=1, space_after=4, line_spacing=1.15)
        set_font(p_tv.add_run("* Chú thích Tiếng Việt: "), size=size - 0.5, bold=True, italic=True)
        add_rich_runs(p_tv, tv_note, size=size - 0.5, italic=True)


def build_clean_sample_docx(samples_data, output_path):
    """File riêng 1: Bài mẫu SẠCH giàu cảm xúc gửi học sinh (hỗ trợ cả Bản Cơ bản 7,5-8,0đ & Bản Nâng cao 9,0+đ + gạch chân Tiếng Việt)."""
    doc = init_doc()
    add_para(doc, samples_data.get("clean_title", "ĐÁP ÁN THAM KHẢO VÀ BÀI VIẾT MẪU"),
             align=WD_ALIGN_PARAGRAPH.CENTER, size=13.5, bold=True, space_after=2, keep_with_next=True)
    if samples_data.get("subtitle"):
        add_para(doc, samples_data["subtitle"], align=WD_ALIGN_PARAGRAPH.CENTER, size=12, italic=True, space_after=6, keep_with_next=True)

    p_sep = add_para(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    p_sep._p.get_or_add_pPr().append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="1" w:color="000000"/></w:pBdr>'))

    for idx_sec, section in enumerate(samples_data.get("sections", [])):
        if section.get("page_break_before") and idx_sec > 0:
            insert_clean_page_break(doc)
        add_para(doc, section["section_heading"], align=WD_ALIGN_PARAGRAPH.LEFT, size=13, bold=True, space_before=6, space_after=4, keep_with_next=True)
        for item in section.get("items", []):
            add_para(doc, item["heading"], align=WD_ALIGN_PARAGRAPH.LEFT, size=13, bold=True, space_before=4, space_after=2.5, keep_with_next=True)
            if item.get("basic_paragraphs"):
                add_para(doc, item.get("basic_label", "Phương án 1 - Bản chuẩn trọng tâm (câu văn sáng rõ, dễ học cho mọi học sinh):"),
                         align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, bold=True, italic=True, space_before=1, space_after=2, keep_with_next=True)
                _render_sample_para_list(doc, item["basic_paragraphs"], tv_note=item.get("basic_tv_note"), size=13, indent=1.0, line_spacing=1.2)
                add_para(doc, item.get("advanced_label", "Phương án 2 - Bản nâng cao giàu cảm xúc (dành cho học sinh khá, giỏi):"),
                         align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, bold=True, italic=True, space_before=2, space_after=2, keep_with_next=True)
            _render_sample_para_list(doc, item.get("paragraphs", []), tv_note=item.get("tv_note"), size=13, indent=1.0, line_spacing=1.2)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    doc.save(output_path)
    print(f"Đã xuất File Bài mẫu SẠCH gửi học sinh: {output_path}")


def build_analysis_docx(samples_data, output_path):
    """File riêng 2: Bản phân tích đối chiếu từng bước ăn điểm theo công thức trong bộ nhớ."""
    doc = init_doc()
    add_para(doc, samples_data.get("analysis_title", "PHÂN TÍCH BÀI MẪU THEO CÔNG THỨC CHẤM Ý"),
             align=WD_ALIGN_PARAGRAPH.CENTER, size=13.5, bold=True, space_after=2, keep_with_next=True)
    if samples_data.get("subtitle"):
        add_para(doc, samples_data["subtitle"], align=WD_ALIGN_PARAGRAPH.CENTER, size=12, italic=True, space_after=2, keep_with_next=True)
    add_para(doc, "(Tài liệu giáo viên dùng giảng bài và hướng dẫn học sinh nhận diện đúng các bước ăn điểm)",
             align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, italic=True, space_after=6)

    p_sep = add_para(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    p_sep._p.get_or_add_pPr().append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="1" w:color="000000"/></w:pBdr>'))

    for idx_sec, section in enumerate(samples_data.get("sections", [])):
        if section.get("page_break_before") and idx_sec > 0:
            insert_clean_page_break(doc)
        add_para(doc, section["section_heading"], align=WD_ALIGN_PARAGRAPH.LEFT, size=13, bold=True, space_before=6, space_after=4, keep_with_next=True)
        for item in section.get("items", []):
            add_para(doc, item["heading"], align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, bold=True, space_before=5, space_after=2, keep_with_next=True)
            if item.get("formula_used"):
                add_para(doc, f"Công thức áp dụng: {item['formula_used']}", align=WD_ALIGN_PARAGRAPH.LEFT, size=11.5, italic=True, space_after=2.5, keep_with_next=True)

            if item.get("paragraphs"):
                add_para(doc, "a. Văn bản bài làm mẫu hoàn chỉnh:", align=WD_ALIGN_PARAGRAPH.LEFT, size=11.5, bold=True, space_after=1.5, keep_with_next=True)
                _render_sample_para_list(doc, item["paragraphs"], tv_note=item.get("tv_note"), size=12, indent=0.8, line_spacing=1.15)

            if item.get("step_mapping"):
                add_para(doc, "b. Bảng đối chiếu từng bước ăn điểm theo công thức:", align=WD_ALIGN_PARAGRAPH.LEFT, size=11.5, bold=True, space_before=2, space_after=2, keep_with_next=True)
                tbl = doc.add_table(rows=1, cols=2)
                tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                set_row_header(tbl.rows[0])
                set_row_cant_split(tbl.rows[0])
                for i, htxt in enumerate(["Bước trong công thức chấm ý", "Nội dung / Câu văn ăn điểm tương ứng trong bài mẫu"]):
                    c = tbl.rows[0].cells[i]
                    c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                    set_cell_shading(c, "EFEFEF")
                    set_cell_margins(c, top=50, bottom=50, left=75, right=75)
                    add_cell_para(c, htxt, align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, bold=True, use_first_para=True)

                for mp in item["step_mapping"]:
                    row = tbl.add_row()
                    set_row_cant_split(row)
                    for c_i, val in enumerate([mp["step"], mp["excerpt"]]):
                        c = row.cells[c_i]
                        c.vertical_alignment = WD_ALIGN_VERTICAL.TOP
                        set_cell_margins(c, top=48, bottom=48, left=75, right=75)
                        al = WD_ALIGN_PARAGRAPH.LEFT if c_i == 0 else WD_ALIGN_PARAGRAPH.JUSTIFY
                        add_cell_para(c, val, align=al, size=11.5, bold=(c_i == 0), space_after=1, line_spacing=1.12, use_first_para=True)

                enforce_grid_borders(tbl)
                set_col_widths(tbl, [4.6, 12.4])

            if item.get("teacher_tip"):
                add_para(doc, f"Lưu ý khi hướng dẫn học sinh: {item['teacher_tip']}",
                         align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=11.5, italic=True, space_before=3, space_after=5)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    doc.save(output_path)
    print(f"Đã xuất File Phân tích bước ăn điểm: {output_path}")


def render_de_cuong(doc, dc_data, start_new_page=False):
    """Xuất Đề cương ôn tập Ngữ văn THCS (4 phần: Đọc hiểu - Tiếng Việt - Viết - Bộ đề 100% Tự luận kèm hướng dẫn)."""
    if start_new_page:
        insert_clean_page_break(doc)

    meta = dc_data.get("header", {})
    hdr_tbl = doc.add_table(rows=1, cols=2)
    hdr_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    remove_table_borders(hdr_tbl)
    c_left, c_right = hdr_tbl.rows[0].cells
    set_cell_margins(c_left, top=0, bottom=30, left=0, right=30)
    set_cell_margins(c_right, top=0, bottom=30, left=30, right=0)

    add_cell_para(c_left, meta.get("school", "TRƯỜNG THCS ..............................."), align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=1, use_first_para=True)
    add_cell_para(c_left, meta.get("dept", "TỔ NGỮ VĂN"), align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=1)
    if meta.get("subtitle_left"):
        add_cell_para(c_left, meta["subtitle_left"], align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, italic=True, space_after=0)

    add_cell_para(c_right, meta.get("title", "ĐỀ CƯƠNG ÔN TẬP KIỂM TRA ĐỊNH KÌ"), align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, space_after=1, use_first_para=True)
    add_cell_para(c_right, meta.get("school_year", "NĂM HỌC 2026 - 2027"), align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=1)
    add_cell_para(c_right, meta.get("subject", "Môn: Ngữ văn 8 (Bộ Kết nối tri thức)"), align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=1)
    if meta.get("note"):
        add_cell_para(c_right, meta["note"], align=WD_ALIGN_PARAGRAPH.CENTER, size=11, italic=True, space_after=0)
    set_col_widths(hdr_tbl, [6.7, 10.3])

    p_sep = add_para(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=2, space_after=6)
    p_sep._p.get_or_add_pPr().append(parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="1" w:color="000000"/></w:pBdr>'))

    if dc_data.get("scope_banner"):
        add_para(doc, dc_data["scope_banner"], align=WD_ALIGN_PARAGRAPH.CENTER, size=12, italic=True, space_after=6)

    for sec in dc_data.get("sections", []):
        if sec.get("page_break"):
            insert_clean_page_break(doc)
        add_para(doc, sec["heading"], align=WD_ALIGN_PARAGRAPH.LEFT, size=13.5, bold=True, space_before=8, space_after=4, keep_with_next=True)
        if sec.get("intro"):
            add_para(doc, sec["intro"], align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=13, space_after=4)

        for blk in sec.get("blocks", []):
            btype = blk.get("type", "item")
            if btype == "subheading":
                add_para(doc, blk["text"], align=WD_ALIGN_PARAGRAPH.LEFT, size=13, bold=True, space_before=5, space_after=2, keep_with_next=True)
            elif btype == "paragraph":
                add_para(doc, blk["text"], align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=13,
                         bold=blk.get("bold", False), italic=blk.get("italic", False),
                         left_indent=blk.get("left_indent", 0), space_after=blk.get("space_after", 3))
            elif btype == "lead_item":
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.left_indent = Cm(blk.get("left_indent", 0.5))
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.line_spacing = 1.15
                if blk.get("label"):
                    r_lbl = p.add_run(blk["label"])
                    set_font(r_lbl, size=13, bold=True)
                r_txt = p.add_run(blk.get("text", ""))
                set_font(r_txt, size=13, bold=False, italic=blk.get("italic", False))
            elif btype == "table":
                t_headers = blk["headers"]
                t_rows = blk["rows"]
                t_widths = blk.get("widths")
                tbl = doc.add_table(rows=1, cols=len(t_headers))
                tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                tbl.autofit = False
                hdr_row = tbl.rows[0]
                set_row_header(hdr_row)
                set_row_cant_split(hdr_row)
                for c_i, htxt in enumerate(t_headers):
                    c = hdr_row.cells[c_i]
                    c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                    set_cell_shading(c, "EAEAEA")
                    set_cell_margins(c, top=60, bottom=60, left=70, right=70)
                    add_cell_para(c, htxt, align=WD_ALIGN_PARAGRAPH.CENTER, size=11.5, bold=True, space_after=0, use_first_para=True)
                for r_vals in t_rows:
                    row = tbl.add_row()
                    set_row_cant_split(row)
                    for c_i, c_txt in enumerate(r_vals):
                        c = row.cells[c_i]
                        c.vertical_alignment = WD_ALIGN_VERTICAL.TOP
                        set_cell_margins(c, top=55, bottom=55, left=70, right=70)
                        for ln_i, ln in enumerate(str(c_txt).split("\n")):
                            add_cell_para(c, ln, align=WD_ALIGN_PARAGRAPH.JUSTIFY if c_i > 0 else WD_ALIGN_PARAGRAPH.LEFT,
                                          size=11.5, bold=(c_i == 0 and ln_i == 0), space_after=1, use_first_para=(ln_i == 0))
                enforce_grid_borders(tbl)
                if t_widths:
                    set_col_widths(tbl, t_widths)
                add_para(doc, "", space_before=0, space_after=3)
            elif btype == "practice_exam":
                if blk.get("page_break"):
                    insert_clean_page_break(doc)
                add_para(doc, blk["title"], align=WD_ALIGN_PARAGRAPH.CENTER, size=13.5, bold=True, space_before=6, space_after=4, keep_with_next=True)
                if blk.get("doc_hieu"):
                    dh = blk["doc_hieu"]
                    add_para(doc, dh.get("heading", "I. PHẦN ĐỌC HIỂU (4,0 điểm)"), align=WD_ALIGN_PARAGRAPH.LEFT, size=13, bold=True, space_after=3, keep_with_next=True)
                    if dh.get("lead"):
                        add_para(doc, dh["lead"], align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=13, bold=True, space_after=4, keep_with_next=True)
                    render_passage_block(doc, dh.get("passage"))
                    for q in dh.get("questions", []):
                        p = doc.add_paragraph()
                        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                        p.paragraph_format.space_before = Pt(2)
                        p.paragraph_format.space_after = Pt(2.5)
                        p.paragraph_format.line_spacing = 1.15
                        r1 = p.add_run(q["label"] + " ")
                        set_font(r1, size=13, bold=True)
                        r2 = p.add_run(q["prompt"])
                        set_font(r2, size=13, bold=False)
                if blk.get("viet"):
                    vt = blk["viet"]
                    add_para(doc, vt.get("heading", "II. PHẦN VIẾT (6,0 điểm)"), align=WD_ALIGN_PARAGRAPH.LEFT, size=13, bold=True, space_before=5, space_after=3, keep_with_next=True)
                    for tq in vt.get("tasks", []):
                        p = doc.add_paragraph()
                        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                        p.paragraph_format.space_before = Pt(2)
                        p.paragraph_format.space_after = Pt(3)
                        p.paragraph_format.line_spacing = 1.15
                        r1 = p.add_run(tq["label"] + " ")
                        set_font(r1, size=13, bold=True)
                        r2 = p.add_run(tq["prompt"])
                        set_font(r2, size=13, bold=False)
                if blk.get("answer_guides"):
                    add_para(doc, blk.get("guide_heading", "GỢI Ý HƯỚNG DẪN TRẢ LỜI"), align=WD_ALIGN_PARAGRAPH.LEFT, size=13, bold=True, italic=True, space_before=5, space_after=3, keep_with_next=True)
                    for gq in blk["answer_guides"]:
                        add_para(doc, gq["label"], align=WD_ALIGN_PARAGRAPH.LEFT, size=12.5, bold=True, space_before=3, space_after=1, keep_with_next=True)
                        for st in gq.get("steps", []):
                            add_para(doc, st, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12.5, left_indent=0.5, space_after=2)


def main():
    parser = argparse.ArgumentParser(description="Xuất trọn bộ file Word Ngữ văn GDPT 2018 (v4.1)")
    parser.add_argument("--input", required=True, help="File JSON dữ liệu tổng hợp")
    parser.add_argument("--output-exam-hdc", default=None, help="File Word Ma trận - Đặc tả - Đề (gộp hoặc Đề A) - HDC")
    parser.add_argument("--output-exam-b-hdc", default=None, help="File Word tách riêng cho Đề B + HDC B (khi tách cặp song song)")
    parser.add_argument("--output-clean-sample", default=None, help="File Word 1: Bài mẫu sạch cho học sinh (hỗ trợ 2 mức năng lực)")
    parser.add_argument("--output-clean-sample-b", default=None, help="File Word Bài mẫu sạch riêng cho Đề B (nếu dùng cặp song song)")
    parser.add_argument("--output-analysis", default=None, help="File Word 2: Phân tích đối chiếu bước ăn điểm")
    parser.add_argument("--output-analysis-b", default=None, help="File Word Phân tích bước ăn điểm riêng cho Đề B (nếu dùng cặp song song)")
    parser.add_argument("--output-de-cuong", default=None, help="File Word Đề cương ôn tập (4 phần: Đọc hiểu - Tiếng Việt - Viết - Bộ đề tự luận hoàn toàn)")
    args = parser.parse_args()

    with open(args.input, "r", encoding="utf-8") as f:
        data = json.load(f)

    if args.output_exam_hdc:
        doc = init_doc()
        first = True
        if data.get("matrix_spec"):
            render_matrix_and_spec(doc, data["matrix_spec"])
            first = False
        if data.get("exam"):
            render_exam(doc, data["exam"], start_new_page=(not first))
            first = False
        if not args.output_exam_b_hdc and data.get("exam_b"):
            render_exam(doc, data["exam_b"], start_new_page=(not first))
            first = False
        if data.get("rubric"):
            render_rubric(doc, data["rubric"], start_new_page=(not first))
            first = False
        if not args.output_exam_b_hdc and data.get("rubric_b"):
            render_rubric(doc, data["rubric_b"], start_new_page=(not first))
        os.makedirs(os.path.dirname(os.path.abspath(args.output_exam_hdc)), exist_ok=True)
        doc.save(args.output_exam_hdc)
        print(f"Đã xuất File Đề & Hướng dẫn chấm: {args.output_exam_hdc}")

    if args.output_exam_b_hdc and (data.get("exam_b") or data.get("rubric_b")):
        doc_b = init_doc()
        first_b = True
        if data.get("matrix_spec"):
            render_matrix_and_spec(doc_b, data["matrix_spec"])
            first_b = False
        if data.get("exam_b"):
            render_exam(doc_b, data["exam_b"], start_new_page=(not first_b))
            first_b = False
        if data.get("rubric_b"):
            render_rubric(doc_b, data["rubric_b"], start_new_page=(not first_b))
        os.makedirs(os.path.dirname(os.path.abspath(args.output_exam_b_hdc)), exist_ok=True)
        doc_b.save(args.output_exam_b_hdc)
        print(f"Đã xuất File Đề B & Hướng dẫn chấm B: {args.output_exam_b_hdc}")

    if args.output_clean_sample and data.get("sample_answers"):
        build_clean_sample_docx(data["sample_answers"], args.output_clean_sample)

    if args.output_clean_sample_b and data.get("sample_answers_b"):
        build_clean_sample_docx(data["sample_answers_b"], args.output_clean_sample_b)

    if args.output_analysis and data.get("sample_answers"):
        build_analysis_docx(data["sample_answers"], args.output_analysis)

    if args.output_analysis_b and data.get("sample_answers_b"):
        build_analysis_docx(data["sample_answers_b"], args.output_analysis_b)

    if args.output_de_cuong and data.get("de_cuong"):
        doc_dc = init_doc()
        render_de_cuong(doc_dc, data["de_cuong"], start_new_page=False)
        os.makedirs(os.path.dirname(os.path.abspath(args.output_de_cuong)), exist_ok=True)
        doc_dc.save(args.output_de_cuong)
        print(f"Đã xuất File Đề cương ôn tập: {args.output_de_cuong}")


if __name__ == "__main__":
    main()
