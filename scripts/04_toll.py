# -*- coding: utf-8 -*-
"""下载并归类「高速费(粤通卡/广东联合电子)」发票。
每封邮件的 zip 含 2 个 PDF：电子发票 + 通行费电子行程单。
关键坑：
  1) 通行日期在『行程信息·入口时间』，不是开票日(2026年xx月xx日)。去空格后日期时间会粘连，
     所以提取通行日期用『ISO日期里排除开票日』的办法最稳。
  2) 用户可能开错税号要重开，老票新票同时在邮箱→用 CORRECT_TAX 过滤+内容哈希去重。
  3) 重复金额(如3张¥31)靠通行日期区分；行程单与发票数量按(日期,金额)配齐。
默认放进 报销单/打车费用/打车发票 和 打车行程单（与打车一起在合思走"发票识别生成费用"）。"""
import os, re, email, zipfile, io, shutil
from collections import Counter
from lib import (imap_login, dec, IMAP_FOLDERS, BASE_DIR, CORRECT_TAX,
                 md5_bytes, find_trip, trip_folder_path)
import pdfplumber

assert CORRECT_TAX, "config.py 里要填 CORRECT_TAX（公司纳税人识别号），否则无法滤掉开错税号的票。"
TMP = "/tmp/报销_高速费"; shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP)

# 1) 下载全部粤通卡 zip→解压 PDF（内容哈希去重）
m = imap_login(); seen = set(); k = 0
for fol in IMAP_FOLDERS:
    try: m.select(f'"{fol}"', readonly=True)
    except Exception: continue
    _, data = m.search(None, "SINCE", "01-Jan-2026")
    for uid in data[0].split():
        _, md = m.fetch(uid, "(RFC822)")
        if not md or not md[0]: continue
        msg = email.message_from_bytes(md[0][1]); frm = dec(msg.get("From", ""))
        if not any(x in frm for x in ("unitoll", "粤通", "96533")): continue
        for part in msg.walk():
            fn = dec(part.get_filename() or "")
            if not fn.lower().endswith(".zip"): continue
            try:
                with zipfile.ZipFile(io.BytesIO(part.get_payload(decode=True))) as zf:
                    for nm in zf.namelist():
                        if nm.lower().endswith(".pdf"):
                            b = zf.read(nm); h = md5_bytes(b)
                            if h in seen: continue
                            seen.add(h)
                            open(os.path.join(TMP, f"{k:03d}.pdf"), "wb").write(b); k += 1
            except zipfile.BadZipFile: pass
m.logout()
print(f"去重后唯一 PDF {k} 个")

# 2) 解析
def toll_date(tt):
    kp = re.search(r"开票日期[:：](\d{4})年(\d{2})月(\d{2})日", tt)
    kpd = f"{kp.group(1)}-{kp.group(2)}-{kp.group(3)}" if kp else None
    for c in re.findall(r"(\d{4}-\d{2}-\d{2})", tt):  # ISO 日期，排除开票日
        if c != kpd: return c
    return None

items = []
for f in sorted(os.listdir(TMP)):
    with pdfplumber.open(os.path.join(TMP, f)) as pdf:
        t = "\n".join(p.extract_text() or "" for p in pdf.pages)
    tt = t.replace(" ", "")
    isinv = "电子发票（" in t or "电子发票(" in t
    if isinv:
        am = re.search(r"小写[）)][¥￥](\d+\.\d{2})", tt) or re.search(r"合计[¥￥](\d+\.\d{2})", tt)
    else:
        am = re.search(r"发票金额[：:](\d+\.?\d*)元", tt) or re.search(r"(\d+\.?\d*)元", tt)
    no = re.search(r"发票号码[:：]?(\d{15,})", tt)
    items.append(dict(path=os.path.join(TMP, f), isinv=isinv, tax=CORRECT_TAX in tt,
                      date=toll_date(tt), amt=round(float(am.group(1)), 2) if am else None,
                      no=no.group(1) if no else "0000"))

# 3) 正确发票（税号对）+ 统计每(日期,金额)需要几张行程单
invs = [i for i in items if i["isinv"] and i["tax"] and i["date"] and i["amt"]]
need = Counter((i["date"], i["amt"]) for i in invs)
print(f"税号正确的发票 {len(invs)} 张")

def place(i, typ):
    folder = trip_folder_path(find_trip(i["date"]))
    sub = "打车发票" if typ == "发票" else "打车行程单"
    dst = os.path.join(folder, "打车费用", sub); os.makedirs(dst, exist_ok=True)
    mmdd = i["date"][5:7] + i["date"][8:10]
    shutil.copy(i["path"], os.path.join(dst, f"高速费_{mmdd}_{i['amt']:.2f}元_{typ}_{i['no'][-4:]}.pdf"))

placed = {}
for i in invs:
    place(i, "发票"); placed.setdefault(find_trip(i["date"]) or "外出公务打车申请", []).append((i["date"], i["amt"]))
got = Counter()
for i in [x for x in items if not x["isinv"] and x["date"] and x["amt"]]:
    key = (i["date"], i["amt"])
    if got[key] >= need.get(key, 0): continue
    got[key] += 1; place(i, "行程单")

print("\n🛣️ 高速费归类：")
for folder in sorted(placed):
    for d, a in sorted(placed[folder]):
        print(f"   {d} ¥{a:>7.2f} → {folder}")

print("\n复核（每个报销单 高速费发票数应=行程单数）：")
for folder in sorted(os.listdir(BASE_DIR)):
    fp = os.path.join(BASE_DIR, folder, "打车费用", "打车发票")
    ip = os.path.join(BASE_DIR, folder, "打车费用", "打车行程单")
    if not os.path.isdir(fp): continue
    fi = len([f for f in os.listdir(fp) if f.startswith("高速费")])
    ii = len([f for f in os.listdir(ip) if f.startswith("高速费")]) if os.path.isdir(ip) else 0
    if fi or ii:
        print(f"   {folder[:30]:32s} 发票{fi} 行程单{ii} {'✓' if fi == ii else '⚠️ 不齐'}")

# 提示缺口：哪些出差日期有票、但邮箱没出到正确税号
print("\n（若某趟高速费没出现，可能是开错税号/还没重开/还在开票中，需用户去重开。）")
