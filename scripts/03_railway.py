# -*- coding: utf-8 -*-
"""下载并归类「12306 铁路电子发票」。
12306 发票是 zip 附件，内含 PDF。解析『乘车日期 + 出发/到达站』，按日期+站点城市匹配出差。
旧票(非2026)、无对应出差的进 铁路票_未匹配出差/。"""
import os, re, shutil, email, zipfile, io
from lib import (imap_login, dec, IMAP_FOLDERS, BASE_DIR, existing_hashes,
                 md5_bytes, find_trip, trip_folder_path, station_city)
import pdfplumber

HOLD = os.path.join(BASE_DIR, "铁路票_未匹配出差"); os.makedirs(HOLD, exist_ok=True)
seen = existing_hashes()
m = imap_login()

newpdf = []
for fol in IMAP_FOLDERS:
    try: m.select(f'"{fol}"', readonly=True)
    except Exception: continue
    _, data = m.search(None, "SINCE", "01-Jan-2026")
    for uid in data[0].split():
        _, md = m.fetch(uid, "(RFC822)")
        if not md or not md[0]: continue
        msg = email.message_from_bytes(md[0][1])
        frm = dec(msg.get("From", ""))
        if "12306" not in frm: continue
        for part in msg.walk():
            fn = dec(part.get_filename() or "")
            if not fn.lower().endswith(".zip"): continue
            payload = part.get_payload(decode=True)
            if not payload: continue
            try:
                with zipfile.ZipFile(io.BytesIO(payload)) as zf:
                    for nm in zf.namelist():
                        if nm.lower().endswith(".pdf"):
                            data2 = zf.read(nm)
                            if md5_bytes(data2) in seen: continue
                            seen.add(md5_bytes(data2))
                            p = os.path.join("/tmp", f"铁路_{len(newpdf)}.pdf")
                            open(p, "wb").write(data2); newpdf.append(p)
            except zipfile.BadZipFile:
                pass
m.logout()
print(f"新增铁路发票 PDF {len(newpdf)} 个")

moved = 0
for p in newpdf:
    with pdfplumber.open(p) as pdf:
        t = "\n".join(pg.extract_text() or "" for pg in pdf.pages)
    md = re.search(r"(\d{4})年(\d{2})月(\d{2})日\s+\d{2}:\d{2}开", t)
    date = f"{md.group(1)}-{md.group(2)}-{md.group(3)}" if md else None
    ms = re.search(r"([一-龥]{2,4})\s+([GDCKZTLgdc]\d+)\s+([一-龥]{2,4})", t)
    frm_st, to_st = (ms.group(1), ms.group(3)) if ms else ("?", "?")
    mf = re.search(r"[¥￥](\d+\.\d{2})", t); fare = mf.group(1) if mf else "?"
    cities = [station_city(frm_st), station_city(to_st)]
    folder = find_trip(date, cities) if date else None
    target = trip_folder_path(folder) if folder else HOLD
    os.makedirs(target, exist_ok=True)
    name = f"铁路_{date}_{frm_st}-{to_st}_{fare}元.pdf" if date else os.path.basename(p)
    dst = os.path.join(target, name)
    if not os.path.exists(dst):
        shutil.copy(p, dst); moved += 1
        tag = os.path.basename(target)
        print(f"  {date} {frm_st}→{to_st} ¥{fare} → {tag}")
print(f"\n归类 {moved} 张铁路发票。")
