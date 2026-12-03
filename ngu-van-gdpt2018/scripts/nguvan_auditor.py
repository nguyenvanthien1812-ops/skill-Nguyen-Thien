# -*- coding: utf-8 -*-
"""
Động cơ thẩm định tự động file Word (.docx) môn Ngữ văn GDPT 2018 (v4.1 - Chuẩn Công văn 6462 & SGK Kết nối tri thức).
Hỗ trợ 4 chế độ kiểm toán (mặc định --mode auto tự nhận diện theo tên & tiêu đề tệp):
  - --mode exam_hdc     : Thẩm định file Ma trận - Đặc tả - Đề (A/B) - Hướng dẫn chấm (Tự luận hoàn toàn cho khối 6-9, 12)
  - --mode clean_sample : Thẩm định File Bài mẫu SẠCH gửi học sinh (1 hoặc 2 mức năng lực)
  - --mode analysis     : Thẩm định File Phân tích bước ăn điểm
  - --mode de_cuong     : Thẩm định File Đề cương ôn tập THCS (cho phép nhắc nhan đề SGK trong mục ôn tập)

Tự động kiểm tra:
  - Cấm tuyệt đối Trắc nghiệm [C02] trong đề kiểm tra giữa kỳ & cuối kỳ 4 khối 6, 7, 8, 9 & 12 (trừ khi bật --allow-mcq)
  - Kiểm toán tỉ lệ Ma trận chuẩn [C03] (25/35/40 cho 6-8; 22,5/35/42,5 cho 9 & 12) & Tổng dung lượng [C04] (~1000 chữ)
  - Cổng khóa thể loại Học kỳ 1 cho cả 4 khối Lớp 6, 7, 8, 9 theo bộ Kết nối tri thức với cuộc sống
  - Quét cảnh báo trùng nhan đề tác phẩm đã học trong SGK Kết nối tri thức
  - 0% ký hiệu AI, 0% cụm văn mẫu sáo rỗng, mật độ từ nối, cân đối ngoặc kép cong, phông chữ Times New Roman
"""

import argparse
import os
import re
import sys
import docx

FORBIDDEN_SYMBOLS = [
    "•", "▪", "❖", "✦", "★", "◆", "○", "▸",
    "👉", "📌", "✅", "❌", "⚡", "💡", "🎯", "🔥", "📚", "✍",
    "→", "⇒", "—", "–", "**", "##", "###", "->", "=>", "[[u]]", "[[/u]]"
]

AI_CLICHES = [
    "bản giao hưởng",
    "tựa một bản hòa ca",
    "bức tranh sống động",
    "bức tranh muôn màu",
    "đánh thức mọi giác quan",
    "hành trình khám phá",
    "thước phim quay chậm",
    "khắc họa một cách sắc nét",
    "một cách sâu sắc và toàn diện",
    "đóng vai trò then chốt",
    "chìa khóa vàng mở cánh cửa",
    "chìa khóa vàng",
    "như một ngọn hải đăng",
    "kim chỉ nam",
    "trong bối cảnh hiện nay",
    "từ đó mở ra",
    "lan tỏa mạnh mẽ",
    "bức thông điệp",
    "không thể phủ nhận rằng",
]

LEAKED_FORMULA_TAGS = [
    "(tầng nghĩa 1)",
    "(tầng nghĩa 2)",
    "(tầng nghĩa 3)",
    "(tầng nghĩa 4)",
    "(chuyển ý)",
    "(khái quát nâng cao",
    "(phân tích đặc sắc nghệ thuật)",
    "nêu luận điểm:",
    "giải thích:",
    "lí lẽ:",
    "bằng chứng:",
]

HK1_FORBIDDEN_BY_GRADE = {
    "6": ["truyền thuyết", "truyện cổ tích", "văn bản nghị luận", "văn bản đa phương thức"],
    "7": ["truyện ngụ ngôn", "truyện khoa học viễn tưởng", "khoa học viễn tưởng"],
    "8": ["thơ tự do", "thành phần biệt lập", "giải thích một hiện tượng tự nhiên"],
    "9": ["thơ tự do", "thơ tám chữ", "thơ 8 chữ", "truyện trinh thám", "danh lam thắng cảnh"],
}

KNTT_SGK_TITLES = [
    "BÀI HỌC ĐƯỜNG ĐỜI ĐẦU TIÊN", "CHUYỆN CỔ TÍCH VỀ LOÀI NGƯỜI", "MÂY VÀ SÓNG",
    "BỨC TRANH CỦA EM GÁI TÔI", "CÔ BÉ BÁN DIÊM", "GIÓ LẠNH ĐẦU MÙA", "CHUYỆN CỔ NƯỚC MÌNH",
    "BẦY CHIM CHÌA VÔI", "ĐI LẤY MẬT", "ĐỒNG DAO MÙA XUÂN", "GẶP LÁ CƠM NẾP",
    "VỪA NHẮM MẮT VỪA MỞ CỬA SỔ", "NGƯỜI THẦY ĐẦU TIÊN", "MÙA XUÂN NHO NHỎ",
    "LÁ CỜ THÊU SÁU CHỮ VÀNG", "QUANG TRUNG ĐẠI PHÁ QUÂN THANH", "THU ĐIẾU",
    "THIÊN TRƯỜNG VÃN VỌNG", "HỊCH TƯỚNG SĨ", "LỄ XƯỚNG DANH KHOA ĐINH DẬU",
    "QUA ĐÈO NGANG", "NAM QUỐC SƠN HÀ", "CHIẾU DỜI ĐÔ", "TINH THẦN YÊU NƯỚC CỦA NHÂN DÂN TA",
    "LẶNG LẼ SA PA", "BẾP LỬA", "ĐỒNG CHÍ", "LÁ ĐỎ", "NHỮNG NGÔI SAO XA XÔI",
    "CHUYỆN NGƯỜI CON GÁI NAM XƯƠNG", "DẾ CHỌI", "BUỔI TIỄN ĐƯA", "NỖI NIỀM CHINH PHỤ",
    "TIẾNG ĐÀN MƯA", "KIM - KIỀU GẶP GỠ", "KIỀU Ở LẦU NGƯNG BÍCH", "TỰ TÌNH",
    "LỤC VÂN TIÊN ĐÁNH CƯỚP, CỨU KIỀU NGUYỆT NGA", "BA CHÀNG SINH VIÊN",
    "BÀI HÁT ĐỒNG SÁU XU", "TIẾNG VIỆT", "MƯA XUÂN", "YÊN TỬ, NÚI THIÊNG"
]


def detect_grade_and_semester(upper_text, grade_arg, sem_arg):
    eff_grade = grade_arg
    if eff_grade == "any":
        for g in ("12", "9", "8", "7", "6"):
            if f"NGỮ VĂN {g}" in upper_text or f"NGỮ VĂN LỚP {g}" in upper_text or f"VĂN {g}" in upper_text:
                eff_grade = g
                break
    eff_sem = sem_arg
    if eff_sem == "any":
        if any(k in upper_text for k in ("GIỮA KÌ II", "GIỮA KỲ II", "GIỮA HỌC KÌ II", "GIỮA HỌC KỲ II")):
            eff_sem = "gk2"
        elif any(k in upper_text for k in ("CUỐI KÌ II", "CUỐI KỲ II", "CUỐI HỌC KÌ II", "CUỐI HỌC KỲ II", "HỌC KÌ II", "HỌC KỲ II")):
            eff_sem = "hk2"
        elif any(k in upper_text for k in ("GIỮA KÌ I", "GIỮA KÌ 1", "GIỮA KỲ I", "GIỮA KỲ 1", "GIỮA HỌC KÌ I", "GIỮA HỌC KỲ I")):
            eff_sem = "gk1"
        elif any(k in upper_text for k in ("CUỐI KÌ I", "CUỐI KÌ 1", "CUỐI KỲ I", "CUỐI KỲ 1", "CUỐI HỌC KÌ I", "HỌC KÌ I", "HỌC KÌ 1")):
            eff_sem = "hk1"
    elif eff_sem == "ck1":
        eff_sem = "hk1"
    elif eff_sem == "ck2":
        eff_sem = "hk2"
    return eff_grade, eff_sem


def detect_mode(path, para_texts, mode_arg):
    if mode_arg != "auto":
        return mode_arg
    fname = os.path.basename(path).upper()
    head = " ".join(para_texts[:6]).upper() if para_texts else ""
    if "DE_CUONG" in fname or "ĐỀ CƯƠNG" in head:
        return "de_cuong"
    if "BAI_MAU" in fname or "BÀI LÀM MẪU" in head or "BÀI MẪU" in head:
        return "clean_sample"
    if "PHAN_TICH" in fname or "PHÂN TÍCH BƯỚC ĂN ĐIỂM" in head:
        return "analysis"
    return "exam_hdc"


def audit_docx(path, mode="auto", grade="any", semester="any", allow_mcq=False):
    if not os.path.exists(path):
        print(f"Lỗi: Không tìm thấy file {path}", file=sys.stderr)
        sys.exit(1)

    doc = docx.Document(path)
    para_texts = [p.text for p in doc.paragraphs if p.text.strip()]
    mode = detect_mode(path, para_texts, mode)

    unique_tcs = set()
    table_cell_texts = []
    duplicate_merge_hits = []
    score_totals = []

    for t_idx, tbl in enumerate(doc.tables):
        for r_idx, row in enumerate(tbl.rows):
            for c_idx, cell in enumerate(row.cells):
                tc_el = cell._tc
                if tc_el in unique_tcs:
                    continue
                unique_tcs.add(tc_el)
                txt = cell.text.strip()
                if txt:
                    table_cell_texts.append(txt)
                    lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
                    if len(lines) == 2 and lines[0] == lines[1] and len(lines[0]) <= 25:
                        duplicate_merge_hits.append(f"Bảng {t_idx+1}, dòng {r_idx+1}, cột {c_idx+1}: {lines[0]!r} lặp 2 lần")
                    if r_idx > 0 and "TỔNG ĐIỂM" in txt.upper():
                        last_val = row.cells[-1].text.strip()
                        score_totals.append((t_idx + 1, txt.replace("\n", " "), last_val))

    all_text = "\n".join(para_texts + table_cell_texts)
    lower_text = all_text.lower()
    upper_text = all_text.upper()

    eff_grade, eff_sem = detect_grade_and_semester(upper_text, grade, semester)
    hk1_genre_violations = []
    if eff_sem in ("gk1", "hk1") and eff_grade in HK1_FORBIDDEN_BY_GRADE:
        hk1_genre_violations = [g for g in HK1_FORBIDDEN_BY_GRADE[eff_grade] if g in lower_text]

    # Quét nhan đề ngữ liệu in hoa căn giữa xem có trùng văn bản SGK Kết nối tri thức không
    sgk_overlap = []
    if mode == "exam_hdc":
        for p in doc.paragraphs:
            ptxt = p.text.strip().upper().replace(" (TRÍCH)", "").strip()
            if ptxt in KNTT_SGK_TITLES:
                sgk_overlap.append(ptxt)

    sym_hits = {s: all_text.count(s) for s in FORBIDDEN_SYMBOLS if s in all_text}
    cliche_hits = {c: lower_text.count(c) for c in AI_CLICHES if c in lower_text}
    leaked_tags = []
    if mode == "clean_sample":
        leaked_tags = [tag for tag in LEAKED_FORMULA_TAGS if tag in lower_text]

    rep_stats = {
        "không chỉ... mà còn": len(re.findall(r"không chỉ.{0,80}mà còn", lower_text)),
        "qua đó": lower_text.count("qua đó"),
        "từ đó": lower_text.count("từ đó"),
        "bằng việc": lower_text.count("bằng việc"),
    }

    straight_quotes = all_text.count('"')
    open_curly = all_text.count("“")
    close_curly = all_text.count("”")
    dot_decimals = re.findall(r"\b\d+\.\d+\s*(?:điểm|đ|%)", lower_text)

    non_tnr_fonts = set()
    for p in doc.paragraphs:
        for r in p.runs:
            if r.text.strip() and r.font.name and r.font.name != "Times New Roman":
                non_tnr_fonts.add(r.font.name)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for r in p.runs:
                        if r.text.strip() and r.font.name and r.font.name != "Times New Roman":
                            non_tnr_fonts.add(r.font.name)

    # Quét vi phạm Trắc nghiệm trong đề kiểm tra giữa/cuối kỳ 4 khối 6, 7, 8, 9 & 12
    mcq_violations = []
    if mode == "exam_hdc" and not allow_mcq and eff_grade in ("6", "7", "8", "9", "12", "any"):
        if "TRẮC NGHIỆM" in upper_text:
            mcq_violations.append("Xuất hiện từ khóa 'TRẮC NGHIỆM' trong đề kiểm tra")
        if re.search(r"(?:^|\s)A\.\s+.{1,120}(?:\n|\s+)B\.\s+.{1,120}(?:\n|\s+)C\.\s+.{1,120}(?:\n|\s+)D\.\s+", all_text):
            mcq_violations.append("Xuất hiện cụm phương án trắc nghiệm A, B, C, D")

    print("=" * 76)
    print(f"KIỂM TOÁN NGỮ VĂN v4.1 [{mode.upper()} | Khối: {eff_grade} | Kì: {eff_sem}]: {os.path.basename(path)}")
    print("=" * 76)
    print(f"- Số đoạn văn: {len(para_texts)} | Số bảng biểu: {len(doc.tables)} | Tổng từ: {len(all_text.split())}")
    print(f"- [E01] Ký hiệu AI cấm: {'ĐẠT (0 lỗi)' if not sym_hits else sym_hits}")
    print(f"- [E02] Cụm văn mẫu AI sáo rỗng: {'ĐẠT (0 lỗi)' if not cliche_hits else cliche_hits}")
    print(f"- [E02] Tần suất cụm nối cần tiết chế: {rep_stats}")
    print(f"- [E02] Dấu ngoặc kép thẳng (\"): {straight_quotes} | Ngoặc kép cong (“ / ”): {open_curly} / {close_curly}")
    print(f"- [E02] Số thập phân dùng dấu chấm: {'ĐẠT (0 lỗi)' if not dot_decimals else dot_decimals}")
    print(f"- [E03] Phông chữ khác Times New Roman: {'ĐẠT (đồng bộ)' if not non_tnr_fonts else sorted(non_tnr_fonts)}")
    print(f"- [E04] Lỗi lặp chữ ở ô gộp bảng: {'ĐẠT (0 lỗi)' if not duplicate_merge_hits else duplicate_merge_hits}")

    if mode == "exam_hdc":
        print(f"- [A01] Ngữ liệu ngoài SGK Kết nối tri thức: {'ĐẠT (0 trùng)' if not sgk_overlap else f'VI PHẠM TRÙNG SGK: {sgk_overlap}'}")
        print(f"- [C02] Khóa 100% Tự luận 4 khối (cấm Trắc nghiệm): {'ĐẠT (0 câu trắc nghiệm)' if not mcq_violations else f'VI PHẠM: {mcq_violations}'}")

        # Kiểm tra [C03] Tỉ lệ Ma trận chuẩn 25/35/40 (Lớp 6-8) và 22,5/35/42,5 (Lớp 9, 12)
        m_text = " ".join(
            " ".join(c.text.replace("\n", " ") for c in row.cells)
            for tbl in doc.tables[:1] for row in tbl.rows
        )
        m_low = m_text.lower()
        if eff_sem not in ("vao10", "hsg"):
            if eff_grade in ("6", "7", "8"):
                ok_ratio = all(tok in m_low for tok in ("25%", "35%", "40%"))
                print(f"- [C03] Tỉ lệ Ma trận chuẩn Khối {eff_grade} (25/35/40): {'ĐẠT' if ok_ratio else 'CẢNH BÁO (chưa thấy đủ mốc 25% / 35% / 40%)'}")
            elif eff_grade in ("9", "12"):
                ok_ratio = ("22,5" in m_low or "22.5" in m_low) and ("35" in m_low) and ("42,5" in m_low or "42.5" in m_low)
                print(f"- [C03] Tỉ lệ Ma trận chuẩn Khối {eff_grade} CV 6462 (22,5/35/42,5): {'ĐẠT' if ok_ratio else 'CẢNH BÁO (lệch khỏi khung 22,5% / 35% / 42,5%)'}")

        # Kiểm tra [C04] Tổng dung lượng ngữ liệu phần Đề thi (chuẩn CV 6462 ~1000 chữ cho 2 phần)
        exam_paras = []
        in_exam = False
        for p in doc.paragraphs:
            t = p.text.strip()
            u = t.upper()
            if "I. PHẦN ĐỌC" in u or "I. ĐỌC" in u or "PHẦN I." in u:
                in_exam = True
            if in_exam:
                if "HƯỚNG DẪN CHẤM" in u or "ĐÁP ÁN" in u:
                    break
                exam_paras.append(t)
        exam_wc = len(" ".join(exam_paras).split())
        if exam_wc > 0:
            len_msg = "ĐẠT (gọn vừa sức 90 phút)" if exam_wc <= 1350 else f"CẢNH BÁO (hơi dài: {exam_wc} từ; CV 6462 khuyến nghị ~1000 chữ cho 2 phần)"
            print(f"- [C04] Dung lượng phần Đề thi ({exam_wc} chữ gồm câu hỏi): {len_msg}")
    if eff_sem in ("gk1", "hk1") and eff_grade in HK1_FORBIDDEN_BY_GRADE:
        print(f"- [C01] Khóa thể loại Học kỳ 1 Lớp {eff_grade} KNTT: {'ĐẠT (đúng phạm vi HK1)' if not hk1_genre_violations else hk1_genre_violations}")

    if mode == "clean_sample":
        print(f"- [V01] Nhãn công thức lộ khung trong bản sạch: {'ĐẠT (0 lỗi)' if not leaked_tags else leaked_tags}")
        over_rep = rep_stats["không chỉ... mà còn"] > 4 or rep_stats["qua đó"] > 4
        print(f"- [V02] Độ tự nhiên mật độ cụm nối: {'CẢNH BÁO (hơi lặp)' if over_rep else 'ĐẠT (tự nhiên)'}")

    if mode == "exam_hdc":
        if score_totals:
            print("- [B01] Các dòng Tổng điểm trong bảng:")
            for t_num, lbl, val in score_totals:
                print(f"    + Bảng {t_num}: {lbl} => {val.replace(chr(10), ' / ')}")
        else:
            print("- [B01] Cảnh báo: Không tìm thấy dòng TỔNG ĐIỂM trong bảng.")

    critical = bool(
        sym_hits
        or cliche_hits
        or duplicate_merge_hits
        or leaked_tags
        or hk1_genre_violations
        or sgk_overlap
        or mcq_violations
        or (open_curly != close_curly)
        or (straight_quotes > 0)
    )
    print("-" * 76)
    print("KẾT LUẬN KỸ THUẬT:", "CẦN RÀ SOÁT SỬA LỖI" if critical else "ĐẠT CHUẨN KỸ THUẬT, ĐÚNG SGK KẾT NỐI TRI THỨC & 0% DẤU VẾT AI")
    print("=" * 76)
    return 1 if critical else 0


def main():
    parser = argparse.ArgumentParser(description="Kiểm toán tự động file Word Ngữ văn GDPT 2018 (v4.1)")
    parser.add_argument("docx_path", help="Đường dẫn file .docx cần thẩm định")
    parser.add_argument("--mode", choices=["auto", "exam_hdc", "clean_sample", "analysis", "de_cuong"], default="auto")
    parser.add_argument("--grade", choices=["any", "6", "7", "8", "9", "12"], default="any",
                        help="Khối lớp THCS/THPT (tự động nhận diện từ tiêu đề đề thi nếu để 'any')")
    parser.add_argument("--semester", choices=["any", "gk1", "hk1", "ck1", "gk2", "hk2", "ck2", "vao10", "hsg"], default="any",
                        help="Học kỳ kiểm tra (tự động khóa thể loại Học kỳ 1 theo SGK Kết nối tri thức)")
    parser.add_argument("--allow-mcq", action="store_true",
                        help="Chỉ bật khi giáo viên chủ động yêu cầu phiếu bài tập trắc nghiệm ngoài đề kiểm tra giữa/cuối kỳ")
    args = parser.parse_args()
    sys.exit(audit_docx(args.docx_path, mode=args.mode, grade=args.grade, semester=args.semester, allow_mcq=args.allow_mcq))


if __name__ == "__main__":
    main()
