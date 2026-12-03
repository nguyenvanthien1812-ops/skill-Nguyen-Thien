# -*- coding: utf-8 -*-
"""
Công cụ bóc tách & phân tích cấu trúc File Đề Ngữ Văn / Đề cương có sẵn (.docx, .docm, .doc, .pdf, .txt)
giúp Agent đọc nhanh Ma trận, khung điểm, thể loại, cấu trúc 100% Tự luận và đề xuất
phương án tạo Đề tương tự, Cặp Đề độc lập song song (Đề A / Đề B) hoặc Đề cương ôn tập chuẩn Kết nối tri thức.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile


def find_soffice():
    for candidate in (
        shutil.which("soffice"),
        shutil.which("libreoffice"),
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ):
        if candidate and os.path.exists(candidate):
            return candidate
    return None


def extract_docm_text(path):
    """Bóc tách trực tiếp văn bản và bảng biểu từ word/document.xml của file .docm/.docx."""
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(path, "r") as z:
        xml_bytes = z.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    body = root.find(f"{ns}body")
    if body is None:
        return ""
    blocks = []

    def para_text(p_elem):
        parts = []
        for elem in p_elem.iter():
            if elem.tag == f"{ns}t" and elem.text:
                parts.append(elem.text)
            elif elem.tag == f"{ns}tab":
                parts.append(" ")
        return re.sub(r"\s+", " ", "".join(parts)).strip()

    for child in body:
        if child.tag == f"{ns}p":
            t = para_text(child)
            if t:
                blocks.append(t)
        elif child.tag == f"{ns}tbl":
            rows_txt = []
            for tr in child.findall(f"{ns}tr"):
                cells_txt = []
                for tc in tr.findall(f"{ns}tc"):
                    ps = [para_text(p) for p in tc.findall(f"{ns}p")]
                    cells_txt.append(re.sub(r"\s+", " ", " / ".join([p for p in ps if p])).strip())
                if any(cells_txt):
                    rows_txt.append(" | ".join(cells_txt))
            if rows_txt:
                blocks.append("[BẢNG BIỂU]\n" + "\n".join(rows_txt))
    return "\n\n".join(blocks)


def extract_doc_text(path):
    """Chuyển đổi .doc cũ sang .docx qua bản sao ASCII tạm bằng LibreOffice Headless rồi bóc tách."""
    soffice = find_soffice()
    if not soffice:
        raise RuntimeError(
            "Không tìm thấy LibreOffice (soffice.exe) để đọc định dạng .doc nhị phân cũ. "
            "Vui lòng lưu file sang .docx hoặc cài LibreOffice."
        )
    tmpdir = tempfile.mkdtemp(prefix="nv_doc_")
    try:
        tmp_in = os.path.join(tmpdir, "input_src.doc")
        shutil.copyfile(path, tmp_in)
        subprocess.run(
            [soffice, "--headless", "--convert-to", "docx", "--outdir", tmpdir, tmp_in],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        out_docx = os.path.join(tmpdir, "input_src.docx")
        if not os.path.exists(out_docx):
            raise RuntimeError("LibreOffice không tạo được file .docx chuyển đổi từ .doc.")
        return extract_docx_text(out_docx)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def extract_docx_text(path):
    import docx
    from docx.oxml.text.paragraph import CT_P
    from docx.oxml.table import CT_Tbl
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    doc = docx.Document(path)
    blocks = []
    for child in doc.element.body.iterchildren():
        if isinstance(child, CT_P):
            t = Paragraph(child, doc).text.strip()
            if t:
                blocks.append(t)
        elif isinstance(child, CT_Tbl):
            tbl = Table(child, doc)
            rows_txt = []
            seen = set()
            for r in tbl.rows:
                cells_txt = []
                for c in r.cells:
                    if c._tc in seen:
                        cells_txt.append("")
                        continue
                    seen.add(c._tc)
                    cells_txt.append(re.sub(r"\s+", " ", c.text.strip()))
                if any(cells_txt):
                    rows_txt.append(" | ".join(cells_txt))
            if rows_txt:
                blocks.append("[BẢNG BIỂU]\n" + "\n".join(rows_txt))
    return "\n\n".join(blocks)


def extract_pdf_text(path):
    import fitz
    doc = fitz.open(path)
    pages = []
    for i, page in enumerate(doc):
        pages.append(f"--- Trang {i+1} ---\n" + page.get_text("text").strip())
    return "\n\n".join(pages)


def analyze_exam_text(text):
    upper = text.upper()
    lower = text.lower()

    grade = "Chưa rõ (cần hỏi hoặc suy theo nội dung)"
    for g in ("12", "11", "10", "9", "8", "7", "6"):
        if re.search(rf"(NGỮ VĂN|MÔN VĂN|VĂN)\s*(LỚP\s*)?{g}\b", upper):
            grade = f"Lớp {g}"
            break

    semester = "Chưa rõ"
    if any(k in upper for k in ("VÀO 10", "VÀO LỚP 10", "TUYỂN SINH 10")):
        semester = "Ôn thi vào lớp 10"
    elif any(k in upper for k in ("GIỮA KÌ II", "GIỮA KỲ II", "GIỮA HỌC KÌ II", "GIỮA HỌC KỲ II", "GIỮA HK II", "GIỮA HK2")):
        semester = "Giữa học kì II"
    elif any(k in upper for k in ("CUỐI KÌ II", "CUỐI KỲ II", "CUỐI HỌC KÌ II", "CUỐI HỌC KỲ II", "HỌC KÌ II", "HỌC KỲ II")):
        semester = "Cuối học kì II"
    elif any(k in upper for k in ("GIỮA KÌ I", "GIỮA KỲ I", "GIỮA KÌ 1", "GIỮA KỲ 1", "GIỮA HỌC KÌ I", "GIỮA HỌC KỲ I", "GIỮA HỌC KÌ 1", "GIỮA HK1", "GIỮA HK I")):
        semester = "Giữa học kì I"
    elif any(k in upper for k in ("CUỐI KÌ I", "CUỐI KỲ I", "CUỐI KÌ 1", "CUỐI HỌC KÌ I", "HỌC KÌ I", "HỌC KỲ I")):
        semester = "Cuối học kì I"

    mcq_opts = len(re.findall(r"\b[ABCD]\.\s+", text))
    has_mcq = mcq_opts >= 8 or "TRẮC NGHIỆM" in upper
    is_outline = "ĐỀ CƯƠNG" in upper
    has_doan_200 = bool(re.search(r"(đoạn văn|200 chữ|7\s*[-–]\s*10 câu|300 chữ)", lower))
    has_bai_600 = bool(re.search(r"(bài văn|600 chữ|500 chữ|400 chữ)", lower))

    doc_hieu_pts = re.findall(r"(?:ĐỌC\s*[-–]?\s*HIỂU)\s*:?\s*\(?([\d,\.]+)\s*ĐIỂM", upper)
    viet_pts = re.findall(r"(?:LÀM VĂN|PHẦN VIẾT|VIẾT)\s*:?\s*\(?([\d,\.]+)\s*ĐIỂM", upper)

    print("=" * 74)
    print("PHÂN TÍCH NHANH CẤU TRÚC TÀI LIỆU NGỮ VĂN TỪ FILE GỐC")
    print("=" * 74)
    print(f"- Loại tài liệu      : {'Đề cương ôn tập' if is_outline else 'Đề kiểm tra / Đáp án'}")
    print(f"- Khối lớp nhận diện : {grade}")
    print(f"- Kỳ kiểm tra        : {semester}")
    print(f"- Điểm Đọc hiểu / Viết: {doc_hieu_pts or ['?']} / {viet_pts or ['?']}")
    print(f"- Hình thức Đọc hiểu : {'Có dấu hiệu Trắc nghiệm' if has_mcq else '100% Tự luận'}")
    if has_mcq and any(g in grade for g in ("6", "7", "8", "9")):
        print("  [LƯU Ý BẮT BUỘC]: Ngữ văn 4 khối 6-9 giữa kỳ và cuối kỳ KHÔNG dùng Trắc nghiệm -> Khi ra đề mới phải chuyển sang 100% Tự luận.")
    print(f"- Phần Viết          : {'Có Đoạn văn ngắn' if has_doan_200 else 'Chưa tách đoạn ngắn'} | {'Có Bài văn dài' if has_bai_600 else 'Chưa thấy lệnh bài văn'}")
    print("-" * 74)
    print("HƯỚNG BIẾN HÓA KHUYẾN NGHỊ (BÁM ĐÚNG SGK KẾT NỐI TRI THỨC):")
    print("1. Tạo Đề tương tự   : Giữ đúng tỷ lệ điểm & 100% Tự luận (6-8: 25/35/40; 9: 22,5/35/42,5), thay 100% ngữ liệu ngoài SGK KNTT đúng phạm vi kỳ học.")
    print("2. Tạo Đề song song  : Dựng 01 Ma trận - Đặc tả chung + Cặp Đề A / Đề B độc lập 100% Tự luận.")
    print("=" * 74)


def main():
    parser = argparse.ArgumentParser(description="Bóc tách và phân tích cấu trúc file đề/đề cương Ngữ văn có sẵn")
    parser.add_argument("input_path", help="Đường dẫn file .docx, .docm, .doc, .pdf hoặc .txt")
    parser.add_argument("--dump-text", default=None, help="Ghi toàn văn nội dung bóc tách ra file .txt để đọc chi tiết")
    args = parser.parse_args()

    ext = os.path.splitext(args.input_path)[1].lower()
    if ext == ".docx":
        try:
            raw = extract_docx_text(args.input_path)
        except Exception:
            raw = extract_docm_text(args.input_path)
    elif ext == ".docm":
        raw = extract_docm_text(args.input_path)
    elif ext == ".doc":
        raw = extract_doc_text(args.input_path)
    elif ext == ".pdf":
        raw = extract_pdf_text(args.input_path)
    elif ext in (".txt", ".md"):
        with open(args.input_path, "r", encoding="utf-8") as f:
            raw = f.read()
    else:
        print(f"Định dạng chưa hỗ trợ trực tiếp: {ext}. Hãy dùng .docx/.docm/.doc/.pdf/.txt hoặc gửi ảnh.", file=sys.stderr)
        sys.exit(1)

    analyze_exam_text(raw)
    if args.dump_text:
        os.makedirs(os.path.dirname(os.path.abspath(args.dump_text)), exist_ok=True)
        with open(args.dump_text, "w", encoding="utf-8") as f:
            f.write(raw)
        print(f"Đã xuất toàn văn nội dung bóc tách tại: {args.dump_text}")
    else:
        print("\nNỘI DUNG BÓC TÁCH TÓM TẮT (4000 KÝ TỰ ĐẦU):")
        print(raw[:4000])


if __name__ == "__main__":
    main()
