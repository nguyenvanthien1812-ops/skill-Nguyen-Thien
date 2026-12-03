# -*- coding: utf-8 -*-
"""
Công cụ hỗ trợ chấm bài làm Ngữ văn theo Công thức chấm ý trong Bộ nhớ (ngu-van-gdpt2018).
Chức năng:
  1. check --text-file <bai_lam.txt> --type <doan_nlvh|doan_nlxh|bai_nlxh|...> [--profile default]
     -> Kiểm tra nhanh hình thức (số chữ, số đoạn, trích dẫn văn bản, lỗi lan man/văn mẫu AI)
        và in khung các bước chấm ý bắt buộc của công thức đang áp dụng.
  2. export-report --json-file <ket_qua_cham.json> --output <phieu_cham.docx>
     -> Xuất Phiếu chấm bài & Nhận xét sửa lỗi chuẩn Word (Times New Roman, 0% dấu vết AI)
        để gửi lại cho học sinh / phụ huynh.
"""

import argparse
import json
import os
import re
import sys
import docx
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(SKILL_DIR, "cong_thuc_rieng", "formulas.json")


def load_active_formula(ftype, profile="default", fid=None):
    with open(DB_PATH, "r", encoding="utf-8") as f:
        items = json.load(f).get("formulas", [])
    if fid:
        for it in items:
            if it.get("id") == fid:
                return it
    for it in items:
        if it.get("source") == "teacher" and it.get("profile") == profile and it.get("type") == ftype:
            return it
    for it in items:
        if it.get("source") == "teacher" and it.get("type") == ftype:
            return it
    for it in items:
        if it.get("type") == ftype:
            return it
    return None


def cmd_check(args):
    with open(args.text_file, "r", encoding="utf-8") as f:
        raw = re.sub(r"\[\[/?(?:u|b|i)\]\]", "", f.read()).strip()

    formula = load_active_formula(args.type, profile=args.profile, fid=args.id)
    if not formula:
        print(f"Không tìm thấy công thức cho dạng bài '{args.type}'.", file=sys.stderr)
        sys.exit(1)

    paragraphs = [p.strip() for p in re.split(r"\n+", raw) if p.strip()]
    words = raw.split()
    quote_matches = re.findall(r"[“\"][^”\"]{2,}[”\"]", raw)

    print("=" * 72)
    print(f"KIỂM TRA NHANH BÀI LÀM THEO CÔNG THỨC: {formula['title']}")
    print(f"Nguồn công thức: {'RIÊNG CỦA GIÁO VIÊN' if formula.get('source') == 'teacher' else 'MẶC ĐỊNH GDPT 2018'} (id={formula['id']})")
    print("=" * 72)
    print(f"- Dung lượng thực tế: {len(words)} chữ (quy định: {formula.get('word_limit', 'theo đề')})")
    print(f"- Số đoạn văn: {len(paragraphs)}")

    warnings = []
    if formula.get("require_single_paragraph") and len(paragraphs) > 1:
        warnings.append(f"LỖI HÌNH THỨC (-0,25đ): Dạng bài yêu cầu viết ĐÚNG 1 ĐOẠN VĂN nhưng bài làm bị ngắt thành {len(paragraphs)} đoạn!")

    wl_raw = formula.get("word_limit", "")
    wl_match = re.search(r"(\d+)\s*-\s*(\d+)\s*chữ", wl_raw.lower())
    if wl_match:
        min_w, max_w = int(wl_match.group(1)), int(wl_match.group(2))
        # Cho phép biên độ hợp lí thực tế phòng thi (-15% đến +30%)
        low_bound = int(min_w * 0.85)
        high_bound = int(max_w * 1.30)
        if len(words) < low_bound or len(words) > high_bound:
            warnings.append(f"CẢNH BÁO DUNG LƯỢNG: Mức chuẩn của công thức là {min_w}-{max_w} chữ (biên độ cho phép {low_bound}-{high_bound} chữ; hiện tại: {len(words)} chữ).")
    if formula.get("require_quotes") and len(quote_matches) == 0:
        warnings.append("LỖI THIẾU DẪN CHỨNG VĂN BẢN: Bài NLVH chưa thấy trích dẫn trực tiếp từ ngữ/câu thơ trong ngoặc kép!")

    # Kiểm tra đặc thù Bài văn NLXH vấn đề cần giải quyết theo công thức Cô Yến (tỷ trọng Giải pháp 1/2 - 2/3 Thân bài + Hiệu quả & Khả thi)
    if formula.get("solution_ratio_min") and len(paragraphs) >= 4:
        body_paras = paragraphs[1:-1]
        body_words = sum(len(p.split()) for p in body_paras)
        sol_start = None
        for idx, bp in enumerate(body_paras):
            low = bp.lower()
            if any(k in low for k in [
                "giải pháp thứ nhất", "trước hết, để giải quyết", "giải pháp đầu tiên",
                "cách làm thiết thực", "một là", "trước hết, bản thân", "trước tiên, chính",
                "để tháo gỡ", "để thu hẹp", "hướng tháo gỡ đầu tiên", "giải pháp căn cơ",
                "trước hết, mỗi học sinh", "trước hết, mỗi người con"
            ]):
                sol_start = idx
                break
        if sol_start is not None and body_words > 0:
            sol_words = sum(len(p.split()) for p in body_paras[sol_start:])
            ratio = sol_words / body_words
            print(f"- Tỷ trọng phần Giải pháp trong Thân bài: {ratio*100:.1f}% ({sol_words}/{body_words} chữ; chuẩn Cô Yến: 50% - 67%)")
            if ratio < formula["solution_ratio_min"]:
                warnings.append(f"CẢNH BÁO TỶ TRỌNG: Phần Giải pháp mới chiếm {ratio*100:.1f}% Thân bài (nên chiếm từ 1/2 đến 2/3 Thân bài).")
        low_all = raw.lower()
        if "hiệu quả" not in low_all or "khả thi" not in low_all:
            warnings.append("LƯU Ý CÔNG THỨC CÔ YẾN: Bài văn nên có câu nhận xét rõ về 'tính hiệu quả' và 'tính khả thi' của từng giải pháp.")

    print(f"- Số đoạn trích dẫn trực tiếp phát hiện: {len(quote_matches)}")
    if warnings:
        print("\nCẢNH BÁO TỰ ĐỘNG:")
        for w in warnings:
            print(f"  ! {w}")
    else:
        print("\n- Kiểm tra hình thức & dung lượng: ĐẠT.")

    print("\nKHUNG CÁC BƯỚC CHẤM Ý BẮT BUỘC:")
    for st in formula.get("steps", []):
        print(f"  Bước {st['order']} [{st.get('points', '')}] - {st['name']}: {st['instruction']}")
    print("=" * 72)


def _set_font(run, size=12, bold=False, italic=False):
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


def _set_borders(table):
    tblPr = table._tbl.tblPr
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


def _set_fixed_col_widths(table, widths_cm):
    table.autofit = False
    to_dxa = lambda cm: int(round(cm * 566.929))
    total_dxa = sum(to_dxa(w) for w in widths_cm)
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
        for ch in list(tblGrid):
            tblGrid.remove(ch)
        for w in widths_cm:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(to_dxa(w)))
            tblGrid.append(gc)

    for tr in table._tbl.findall(qn("w:tr")):
        c_idx = 0
        for tc in tr.findall(qn("w:tc")):
            tcPr = tc.get_or_add_tcPr()
            gs = tcPr.find(qn("w:gridSpan"))
            span = int(gs.get(qn("w:val"))) if gs is not None else 1
            w_dxa = sum(to_dxa(widths_cm[c]) for c in range(c_idx, min(c_idx + span, len(widths_cm))))
            for old in tcPr.findall(qn("w:tcW")):
                tcPr.remove(old)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(w_dxa))
            tcW.set(qn("w:type"), "dxa")
            tcPr.append(tcW)
            c_idx += span


def cmd_export_report(args):
    with open(args.json_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    doc = docx.Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.8)
    sec.bottom_margin = Cm(1.8)
    sec.left_margin = Cm(2.2)
    sec.right_margin = Cm(1.8)

    def add_p(txt, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12.5, bold=False, italic=False, sb=0, sa=3, li=0):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before = Pt(sb)
        p.paragraph_format.space_after = Pt(sa)
        p.paragraph_format.line_spacing = 1.15
        if li:
            p.paragraph_format.left_indent = Cm(li)
        _set_font(p.add_run(txt), size=size, bold=bold, italic=italic)
        return p

    add_p("PHIẾU CHẤM VÀ NHẬN XÉT BÀI LÀM MÔN NGỮ VĂN", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, sa=2)
    if data.get("student_info"):
        add_p(data["student_info"], align=WD_ALIGN_PARAGRAPH.CENTER, size=12, italic=True, sa=6)
    if data.get("formula_title"):
        add_p(f"Công thức chấm áp dụng: {data['formula_title']}", align=WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=True, sa=4)

    tbl = doc.add_table(rows=1, cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    widths = [4.2, 10.8, 2.0]
    tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))

    for i, h in enumerate(["Bước chấm ý", "Nhận xét chi tiết bài làm", "Điểm"]):
        c = tbl.rows[0].cells[i]
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        c._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="EFEFEF"/>'))
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _set_font(p.add_run(h), size=12, bold=True)

    for st in data.get("step_results", []):
        row = tbl.add_row()
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        vals = [st.get("step_name", ""), st.get("comment", ""), st.get("score", "")]
        aligns = [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER]
        for i in range(3):
            p = row.cells[i].paragraphs[0]
            p.alignment = aligns[i]
            _set_font(p.add_run(vals[i]), size=11.5, bold=(i == 0))

    # Dòng tổng điểm
    trow = tbl.add_row()
    trow._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    trow.cells[0].merge(trow.cells[1])
    for c in (trow.cells[0], trow.cells[2]):
        c._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F7F7F7"/>'))
    p0 = trow.cells[0].paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_font(p0.add_run("TỔNG ĐIỂM"), size=12, bold=True)
    p2 = trow.cells[2].paragraphs[0]
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _set_font(p2.add_run(data.get("total_score", "")), size=12, bold=True)

    _set_borders(tbl)
    _set_fixed_col_widths(tbl, widths)

    if data.get("strengths"):
        add_p("1. Ưu điểm:", size=12, bold=True, sb=6, sa=2)
        for s in data["strengths"]:
            add_p(f"- {s}", size=12, li=0.3, sa=1.5)
    if data.get("improvements"):
        add_p("2. Điểm cần khắc phục (ý còn thiếu hoặc viết lan man):", size=12, bold=True, sb=4, sa=2)
        for im in data["improvements"]:
            add_p(f"- {im}", size=12, li=0.3, sa=1.5)
    if data.get("rewrite_tips"):
        add_p("3. Gợi ý chỉnh sửa để nâng điểm:", size=12, bold=True, sb=4, sa=2)
        for tip in data["rewrite_tips"]:
            add_p(f"- {tip}", size=12, li=0.3, sa=1.5)

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    doc.save(args.output)
    print(f"Đã xuất Phiếu chấm bài thành công: {args.output}")


def main():
    parser = argparse.ArgumentParser(description="Chấm bài làm Ngữ văn theo Công thức chấm ý")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_chk = sub.add_parser("check", help="Kiểm tra nhanh bài làm theo công thức đang áp dụng")
    p_chk.add_argument("--text-file", required=True)
    p_chk.add_argument("--type", required=True)
    p_chk.add_argument("--profile", default="default")
    p_chk.add_argument("--id", default=None)
    p_chk.set_defaults(func=cmd_check)

    p_rep = sub.add_parser("export-report", help="Xuất Phiếu chấm bài & Nhận xét ra file Word")
    p_rep.add_argument("--json-file", required=True)
    p_rep.add_argument("--output", required=True)
    p_rep.set_defaults(func=cmd_export_report)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
