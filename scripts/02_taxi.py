# -*- coding: utf-8 -*-
"""下载并归类「高德打车」发票+行程单。
按行程单里的『上车时间+城市』匹配出差；发票与行程单成对搬运；内容哈希去重。
匹配不上出差日期的（日常本地打车）进 外出公务打车申请/。"""
import os, re, shutil, email
from lib import (imap_login, dec, IMAP_FOLDERS, BASE_DIR, UNCLASS,
                 existing_hashes, md5_bytes, find_trip, trip_folder_path,
                 station_city, parse_gaode_itinerary)
import pdfplumber

TMP = "/tmp/报销_高德"; os.makedirs(TMP, exist_ok=True)
seen = existing_hashes()
m = imap_login()

# 1) 下载所有未见过的高德 PDF
new = []
for fol in IMAP_FOLDERS:
    try: m.select(f'"{fol}"', readonly=True)
    except Exception: continue
    _, data = m.search(None, "SINCE", "01-Jan-2026")
    for uid in data[0].split():
        _, md = m.fetch(uid, "(RFC822)")
        if not md or not md[0]: continue
        msg = email.message_from_bytes(md[0][1])
        for part in msg.walk():
            fn = dec(part.get_filename() or "")
            if not (fn.lower().endswith(".pdf") and "高德" in fn): continue
            payload = part.get_payload(decode=True)
            if not payload: continue
            h = md5_bytes(payload)
            if h in seen: continue
            seen.add(h)
            p = os.path.join(TMP, fn); open(p, "wb").write(payload); new.append(p)
m.logout()
print(f"新增高德 PDF {len(new)} 个")

# 2) 用行程单定位日期+城市，发票配对一起搬
moved = 0
for it in [p for p in new if "行程单" in os.path.basename(p)]:
    fn = os.path.basename(it)
    if "顺风车" in fn:  # 顺风车单独处理，见 06
        continue
    rides = parse_gaode_itinerary(it, fn)
    date = rides[0]["st"][:10] if rides and rides[0]["st"] else None
    city = station_city(re.sub(r"[^一-龥]", "", rides[0]["s"]))[:3] if rides and rides[0]["s"] else None
    # 城市更可靠的来源：行程单文本里的 "XX市"
    with pdfplumber.open(it) as pdf:
        txt = pdf.pages[0].extract_text() or ""
    cm = re.search(r"([一-龥]{1,3})市", txt)
    cities = [cm.group(1)] if cm else ([city] if city else [])
    target = trip_folder_path(find_trip(date, cities))
    inv = fn.replace("电子行程单", "电子发票")
    for f in (fn, inv):
        src = os.path.join(TMP, f)
        if os.path.exists(src):
            os.makedirs(target, exist_ok=True)
            shutil.move(src, os.path.join(target, f)); moved += 1

# 3) 落单的发票（无配对行程单）按发票文本里的日期兜底
for p in [x for x in new if os.path.exists(x) and "发票" in os.path.basename(x) and "行程单" not in os.path.basename(x)]:
    with pdfplumber.open(p) as pdf:
        txt = "\n".join(pg.extract_text() or "" for pg in pdf.pages)
    dm = re.search(r"(\d{4}-\d{2}-\d{2})", txt)
    target = trip_folder_path(find_trip(dm.group(1) if dm else None))
    os.makedirs(target, exist_ok=True)
    shutil.move(p, os.path.join(target, os.path.basename(p))); moved += 1

print(f"搬运 {moved} 个文件入申请单文件夹（含外出公务）。")
