# -*- coding: utf-8 -*-
"""纸质出租车票分类。读 BASE_DIR/纸质发票待分类/ 里的票。
优先按『文件名日期』分类；读不出再 OCR。
推荐用户把纸质票命名为  日期-起点-终点-金额元.pdf （如 0306-XX站-XX目的地-52元.pdf），
脚本取开头4位作日期(MMDD)、最后两段作起终点、金额元作金额，最稳。
OCR 仅用于实在没命名的扫描件（热敏票面日期金额常读不出，建议让用户手填文件名）。"""
import os, re, shutil
from lib import BASE_DIR, UNCLASS, find_trip, trip_folder_path

STAGE = os.path.join(BASE_DIR, "纸质发票待分类")

def parse_name(fn):
    """返回 (date 'YYYY-MM-DD'|None, 起点, 终点, 金额)。"""
    base = re.sub(r"\.(pdf|jpe?g|png|heic)$", "", fn, flags=re.I)
    am = re.search(r"(\d+\.?\d*)\s*元", base)
    amt = am.group(1) if am else ""
    core = re.sub(r"-\d+\.?\d*\s*元", "", base)
    pt = core.split("-")
    s, e = (pt[-2], pt[-1]) if len(pt) >= 3 else ("", "")
    md = re.match(r"^(\d{2})(\d{2})(?:\D|$)", base)
    date = f"2026-{md.group(1)}-{md.group(2)}" if md else None
    return date, s, e, amt

def ocr_date(path):
    """扫描件兜底 OCR，仅取日期。需要 easyocr(+pymupdf 渲染 PDF)。"""
    try:
        import easyocr, fitz, re as _re
        reader = easyocr.Reader(["ch_sim", "en"], gpu=False, verbose=False)
        if path.lower().endswith(".pdf"):
            doc = fitz.open(path); doc[0].get_pixmap(dpi=300).save("/tmp/_p.png"); doc.close()
            img = "/tmp/_p.png"
        else:
            img = path
        txt = " ".join(reader.readtext(img, detail=0, paragraph=True))
        m = _re.search(r"(20\d{2})[年\-/.](\d{1,2})[月\-/.](\d{1,2})", txt)
        if m: return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    except Exception as e:
        print(f"    OCR 失败: {e}")
    return None

if not os.path.isdir(STAGE):
    print(f"没有 {STAGE}，先把纸质票扫描/拍照放进去。"); raise SystemExit
files = [f for f in os.listdir(STAGE) if f.lower().endswith((".pdf", ".jpg", ".jpeg", ".png", ".heic"))]
ok = unk = 0
for fn in sorted(files):
    date, s, e, amt = parse_name(fn)
    if not date:
        date = ocr_date(os.path.join(STAGE, fn))
    folder = find_trip(date) if date else None
    target = trip_folder_path(folder)
    # 纸质票统一进该报销单的 打车发票/（没有则先放报销单根目录，待 07 建结构时归位）
    inv = os.path.join(target, "打车费用", "打车发票")
    dst_dir = inv if os.path.isdir(os.path.dirname(inv)) or folder else target
    os.makedirs(dst_dir, exist_ok=True)
    shutil.move(os.path.join(STAGE, fn), os.path.join(dst_dir, fn))
    if folder:
        print(f"  ✅ {date} {s}→{e} ¥{amt} → {folder}"); ok += 1
    else:
        print(f"  ❓ {fn}（日期={date} 无对应出差）→ 外出公务打车申请"); unk += 1
print(f"\n归类 {ok} 张，未匹配 {unk} 张（在 外出公务打车申请，多为非出差日本地票）。")
