# -*- coding: utf-8 -*-
"""
Quản lý Bộ nhớ Công thức Viết & Chấm Ý Môn Ngữ Văn (ngu-van-gdpt2018).
Hỗ trợ:
  - list [--profile ...] [--type ...]
  - get [--id ...] [--type ...] [--profile ...]
  - add --json-file <path.json>
  - import-docx <path.docx> --id <id> --type <type> --title <title> [--profile default] [--grade 9]
  - delete --id <id>
"""

import argparse
import json
import os
import sys
from datetime import datetime

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEM_DIR = os.path.join(SKILL_DIR, "cong_thuc_rieng")
DB_PATH = os.path.join(MEM_DIR, "formulas.json")


def load_db():
    if not os.path.exists(DB_PATH):
        os.makedirs(MEM_DIR, exist_ok=True)
        return {"version": "3.1", "formulas": []}
    with open(DB_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_db(db):
    os.makedirs(MEM_DIR, exist_ok=True)
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


def export_markdown_backup(formula):
    """Lưu thêm bản .md dễ đọc trong cong_thuc_rieng/ cho mỗi công thức riêng của giáo viên."""
    if formula.get("source") != "teacher":
        return
    md_path = os.path.join(MEM_DIR, f"{formula['id']}.md")
    lines = [
        f"# {formula.get('title', formula['id'])}",
        "",
        f"- **Mã công thức:** `{formula['id']}`",
        f"- **Hồ sơ giáo viên:** `{formula.get('profile', 'default')}`",
        f"- **Dạng bài:** `{formula.get('type', 'custom')}`",
        f"- **Khối lớp:** {formula.get('grade', '6-12')}",
        f"- **Dung lượng:** {formula.get('word_limit', 'Theo yêu cầu đề')}",
        f"- **Cập nhật:** {formula.get('updated_at', '')}",
        "",
        "## Trình tự các bước chấm ý bắt buộc",
        "",
    ]
    for st in formula.get("steps", []):
        pts = f" ({st['points']})" if st.get("points") else ""
        lines.append(f"### Bước {st.get('order', '')}: {st.get('name', '')}{pts}")
        lines.append(st.get("instruction", ""))
        if st.get("lead_in"):
            lines.append(f"- *Mẫu câu dẫn gợi ý:* {st['lead_in']}")
        lines.append("")

    if formula.get("avoid"):
        lines.append("## Lưu ý tránh lan man / mất điểm")
        for a in formula["avoid"]:
            lines.append(f"- {a}")
        lines.append("")

    if formula.get("sample_excerpt"):
        lines.append("## Đoạn mẫu tham chiếu của giáo viên")
        lines.append(formula["sample_excerpt"])
        lines.append("")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def cmd_list(args):
    db = load_db()
    items = db.get("formulas", [])
    if args.profile:
        items = [x for x in items if x.get("profile") == args.profile or x.get("source") == "default"]
    if args.type:
        items = [x for x in items if x.get("type") == args.type]

    # Ưu tiên hiển thị công thức riêng của giáo viên lên trước
    items.sort(key=lambda x: (0 if x.get("source") == "teacher" else 1, x.get("type", ""), x.get("id", "")))

    if not items:
        print("Chưa có công thức nào phù hợp.")
        return

    print(f"Tổng số công thức trong bộ nhớ: {len(items)}")
    print("-" * 80)
    for it in items:
        tag = "[RIÊNG CỦA GV]" if it.get("source") == "teacher" else "[MẶC ĐỊNH]"
        print(f"{tag} id={it['id']} | profile={it.get('profile','default')} | type={it.get('type')} | lớp={it.get('grade','')}")
        print(f"    Tên: {it.get('title')} ({len(it.get('steps', []))} bước)")


def cmd_get(args):
    db = load_db()
    items = db.get("formulas", [])
    found = None
    if args.id:
        for it in items:
            if it.get("id") == args.id:
                found = it
                break
    elif args.type:
        prof = args.profile or "default"
        # Ưu tiên 1: teacher + đúng profile + đúng type
        for it in items:
            if it.get("source") == "teacher" and it.get("profile") == prof and it.get("type") == args.type:
                found = it
                break
        # Ưu tiên 2: teacher (bất kỳ profile) + đúng type
        if not found:
            for it in items:
                if it.get("source") == "teacher" and it.get("type") == args.type:
                    found = it
                    break
        # Ưu tiên 3: default + đúng type
        if not found:
            for it in items:
                if it.get("type") == args.type:
                    found = it
                    break

    if not found:
        print("Không tìm thấy công thức phù hợp.", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(found, ensure_ascii=False, indent=2))


def cmd_add(args):
    with open(args.json_file, "r", encoding="utf-8") as f:
        new_item = json.load(f)

    required = ["id", "type", "title", "steps"]
    for k in required:
        if k not in new_item or not new_item[k]:
            print(f"Thiếu trường bắt buộc: {k}", file=sys.stderr)
            sys.exit(1)

    new_item.setdefault("profile", "default")
    new_item["source"] = "teacher"
    new_item["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    db = load_db()
    formulas = db.get("formulas", [])
    replaced = False
    for i, it in enumerate(formulas):
        if it.get("id") == new_item["id"]:
            formulas[i] = new_item
            replaced = True
            break
    if not replaced:
        formulas.append(new_item)
    db["formulas"] = formulas
    save_db(db)
    export_markdown_backup(new_item)
    action = "Đã cập nhật" if replaced else "Đã lưu mới"
    print(f"{action} công thức riêng: {new_item['id']} ({new_item['title']})")


def cmd_import_docx(args):
    import docx
    if not os.path.exists(args.docx_path):
        print(f"Không tìm thấy file: {args.docx_path}", file=sys.stderr)
        sys.exit(1)

    doc = docx.Document(args.docx_path)
    raw_lines = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for tbl in doc.tables:
        for row in tbl.rows:
            seen_tc = set()
            cells_txt = []
            for c in row.cells:
                if c._tc in seen_tc:
                    continue
                seen_tc.add(c._tc)
                if c.text.strip():
                    cells_txt.append(c.text.strip().replace("\n", " "))
            row_txt = " | ".join(cells_txt)
            if row_txt:
                raw_lines.append(row_txt)

    steps = []
    for idx, line in enumerate(raw_lines, 1):
        steps.append({
            "order": idx,
            "name": f"Ý {idx}",
            "points": "",
            "instruction": line,
        })

    new_item = {
        "id": args.id,
        "profile": args.profile,
        "source": "teacher",
        "type": args.type,
        "grade": args.grade,
        "title": args.title,
        "word_limit": args.word_limit or "",
        "steps": steps,
        "avoid": [],
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    db = load_db()
    formulas = db.get("formulas", [])
    formulas = [x for x in formulas if x.get("id") != args.id]
    formulas.append(new_item)
    db["formulas"] = formulas
    save_db(db)
    export_markdown_backup(new_item)
    print(f"Đã nhập công thức từ Word ({len(steps)} dòng/ý): {args.id}")


def cmd_delete(args):
    db = load_db()
    formulas = db.get("formulas", [])
    target = [x for x in formulas if x.get("id") == args.id]
    if not target:
        print(f"Không tìm thấy công thức id={args.id}", file=sys.stderr)
        sys.exit(1)
    if target[0].get("source") == "default" and not args.force:
        print("Không xóa công thức mặc định (dùng --force nếu thực sự muốn xóa).", file=sys.stderr)
        sys.exit(1)
    db["formulas"] = [x for x in formulas if x.get("id") != args.id]
    save_db(db)
    md_path = os.path.join(MEM_DIR, f"{args.id}.md")
    if os.path.exists(md_path):
        os.remove(md_path)
    print(f"Đã xóa công thức: {args.id}")


def main():
    parser = argparse.ArgumentParser(description="Quản lý Bộ nhớ Công thức viết môn Ngữ văn")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="Liệt kê các công thức trong bộ nhớ")
    p_list.add_argument("--profile", default=None)
    p_list.add_argument("--type", default=None)
    p_list.set_defaults(func=cmd_list)

    p_get = sub.add_parser("get", help="Lấy chi tiết công thức đang áp dụng")
    p_get.add_argument("--id", default=None)
    p_get.add_argument("--type", default=None)
    p_get.add_argument("--profile", default="default")
    p_get.set_defaults(func=cmd_get)

    p_add = sub.add_parser("add", help="Thêm hoặc cập nhật công thức riêng từ file JSON")
    p_add.add_argument("--json-file", required=True)
    p_add.set_defaults(func=cmd_add)

    p_imp = sub.add_parser("import-docx", help="Nhập nhanh công thức viết từ file Word .docx")
    p_imp.add_argument("docx_path")
    p_imp.add_argument("--id", required=True)
    p_imp.add_argument("--type", required=True)
    p_imp.add_argument("--title", required=True)
    p_imp.add_argument("--profile", default="default")
    p_imp.add_argument("--grade", default="9")
    p_imp.add_argument("--word-limit", default="")
    p_imp.set_defaults(func=cmd_import_docx)

    p_del = sub.add_parser("delete", help="Xóa công thức theo id")
    p_del.add_argument("--id", required=True)
    p_del.add_argument("--force", action="store_true")
    p_del.set_defaults(func=cmd_delete)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
