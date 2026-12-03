# Skill Ngữ Văn GDPT 2018 (`ngu-van-gdpt2018` v4.1 – Chuẩn CV 6462/SGDĐT-GDMNPT & 100% Tự Luận Khối 6–9 KNTT)

Bộ công cụ chuyên sâu toàn diện dành cho giáo viên Ngữ văn (trọng tâm **Lớp 6, 7, 8, 9** thống nhất duy nhất bộ sách **Kết nối tri thức với cuộc sống**, Ôn thi vào lớp 10 & Học sinh giỏi THCS):

- **Bắt buộc 100% Tự luận cho cả 4 khối 6, 7, 8, 9 (KHÔNG dùng Trắc nghiệm):** Toàn bộ đề kiểm tra giữa kỳ & cuối kỳ cả 4 khối dùng `7 câu Tự luận = 10,0đ` (`5 câu Đọc hiểu = 4,0đ` + `2 câu Viết = 2,0đ + 4,0đ`); Ma trận chuẩn `25% NB - 35% TH - 40% VD` (Lớp 6–8) và `22,5% NB - 35% TH - 42,5% VD` (Lớp 9). Bộ kiểm toán `nguvan_auditor.py` tự động chặn tuyệt đối mọi câu trắc nghiệm lọt vào đề thi giữa/cuối kỳ 6–9.
- **Tạo đề từ File đề/đề cương có sẵn (`.docx`, `.docm`, `.doc`, `.pdf`, ảnh) theo 2 chế độ:**
  1. **Đề tương tự bám Ma trận gốc (có biến hóa đa dạng):** Giữ chuẩn khung điểm và tỷ lệ mức độ của file gốc (tự chuyển đề cũ có trắc nghiệm sang 100% Tự luận), thay 100% ngữ liệu mới ngoài SGK Kết nối tri thức và xoay vòng câu hỏi Đọc hiểu – Tiếng Việt – Viết.
  2. **Cặp Đề Độc Lập Song Song (Đề A & Đề B):** Chung 01 Ma trận – Bản đặc tả, dùng 2 văn bản ngữ liệu hoàn toàn độc lập nhưng tương đương độ dài & độ khó (có thể gộp hoặc tách riêng hẳn file Đề A / Đề B).
- **Soạn Đề Cương Ôn Tập 4 Phần (A–D):** Đọc hiểu trọng tâm thể loại + Hệ thống Thực hành Tiếng Việt + Phương pháp Viết + Bộ đề luyện tập 100% Tự luận kèm Gợi ý trả lời.
- **Hỗ trợ trọn vẹn Khối 6, 7, 8, 9 Kết nối tri thức:** Khóa cứng phân phối thể loại cho **16 kỳ kiểm tra (GK1, CK1, GK2, CK2 Lớp 6–9)**, tự động quét tránh trùng toàn bộ văn bản trong SGK KNTT từ lớp 6 đến lớp 9, tích hợp đủ 36 đơn vị Thực hành Tiếng Việt (gạch chân + chú thích).
- **30 công thức chấm ý thực chiến trong bộ nhớ (`formulas.json` v4.1):** Ưu tiên mặc định số 1 hệ công thức Cô Yến cho lớp 9 & ôn thi vào 10, đồng bộ đầy đủ khung Lớp 6–8 (*Đoạn 7–10 câu*, *Đoạn 300 chữ thơ 4–5 chữ*, *Kể tham quan di tích lịch sử văn hóa*, *NLXH tư tưởng đạo lí*, *Tự sự trải nghiệm*, *Đóng vai cổ tích*, *Biểu cảm*, *Thuyết minh*, *Thơ Đường luật/Trào phúng*, *Kịch/Bi kịch*, *Lí luận HSG*).
- **Xuất tách 3 file Word sạch đẹp (0% ký hiệu & mùi AI):**
  1. `1_DE_VA_HDC_*.docx`: Ma trận & Đặc tả + Đề (A/B) + Hướng dẫn chấm mở chi tiết `0,25đ`.
  2. `2_BAI_MAU_SACH_*.docx`: Bài mẫu giàu cảm xúc cho học sinh (hỗ trợ phân hóa **2 mức Cơ bản & Nâng cao**).
  3. `3_PHAN_TICH_BUOC_AN_DIEM_*.docx`: Bảng đối chiếu 2 cột từng bước công thức với câu văn ăn điểm.

## Cài đặt nhanh 1-click trên máy mới
1. Nhấp đúp `cai_dat_tu_dong.bat` (cài môi trường Python & thư viện `python-docx`, `pymupdf` trong 1 lần đầu).
2. Nhấp đúp `NAP_VAO_ANTIGRAVITY.bat` để nạp skill vào `%USERPROFILE%\.gemini\config\skills\ngu-van-gdpt2018` (giữ nguyên toàn bộ công thức riêng giáo viên đã thêm).
3. Xem nhanh toàn bộ các câu lệnh mồi & câu lệnh mẫu cho từng tình huống tại [HUONG_DAN_CHO_GIAO_VIEN.txt](./HUONG_DAN_CHO_GIAO_VIEN.txt) hoặc bản Word [CAM_NANG_CAU_LENH_NGU_VAN.docx](./CAM_NANG_CAU_LENH_NGU_VAN.docx).
