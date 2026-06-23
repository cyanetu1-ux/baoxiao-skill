# -*- coding: utf-8 -*-
"""报销整理 · 共用工具。所有步骤脚本 from lib import *。"""
import os, re, sys, imaplib, email, zipfile, io, hashlib, base64
from email.header import decode_header
from datetime import datetime

# ── 读取 config.py（在 skill 根目录）──
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _root)
try:
    import config as CFG
except ImportError:
    sys.exit("❌ 找不到 config.py。先把 config.example.py 复制成 config.py 并填好。")

BASE_DIR      = CFG.BASE_DIR
TRIPS         = CFG.TRIPS
TEMPLATE_XLSX = getattr(CFG, "TEMPLATE_XLSX", "")
CORRECT_TAX   = getattr(CFG, "CORRECT_TAX", "")
IMAP_FOLDERS  = getattr(CFG, "IMAP_FOLDERS", ["INBOX"])
UNCLASS       = os.path.join(BASE_DIR, "外出公务打车申请")

# ── 邮件头解码 ──
def dec(s):
    out = []
    for part, enc in decode_header(s or ""):
        out.append(part.decode(enc or "utf-8", "ignore") if isinstance(part, bytes) else part)
    return "".join(out)

# ── IMAP 连接（QQ）──
def imap_login():
    m = imaplib.IMAP4_SSL("imap.qq.com", 993)
    m.login(CFG.QQ_EMAIL, CFG.AUTH_CODE)
    return m

# ── Modified UTF-7 文件夹名解码（QQ 中文文件夹）──
def imap_utf7_decode(name):
    def seg(m):
        s = m.group(1)
        if s == "": return "&"
        b = s.replace(",", "/"); pad = "=" * ((4 - len(b) % 4) % 4)
        try: return base64.b64decode(b + pad).decode("utf-16-be")
        except Exception: return m.group(0)
    return re.sub(r"&([A-Za-z0-9+,]*)-", seg, name)

# ── 出差匹配：按日期(必)+城市(辅) ──
def find_trip(date_str, cities=None):
    """date_str='YYYY-MM-DD'；cities=该票出现的城市列表。返回 folder 名或 None。"""
    if not date_str: return None
    try: d = datetime.strptime(date_str[:10], "%Y-%m-%d")
    except ValueError: return None
    matched = [t for t in TRIPS
               if datetime.strptime(t["start"], "%Y-%m-%d") <= d <= datetime.strptime(t["end"], "%Y-%m-%d")]
    if not matched: return None
    if cities:
        for t in matched:
            for c in cities:
                if c and any(c in x or x in c for x in t["cities"]):
                    return t["folder"]
    return matched[0]["folder"]

def trip_folder_path(folder):  # 绝对路径，None→外出公务
    return os.path.join(BASE_DIR, folder) if folder else UNCLASS

def shiyou_of(folder):  # 取事由：folder 名最后一段
    return folder.split("_")[-1] if "_" in folder else folder

# ── 车站名 → 城市 ──
def station_city(st):
    sp = {"光明城":"深圳","庆盛":"广州","虹桥":"上海","上海虹桥":"上海",
          "广州南":"广州","广州东":"广州","福田":"深圳"}
    if st in sp: return sp[st]
    for suf in "东南西北":
        if len(st) > 2 and st.endswith(suf): return st[:-1]
    return st

# ── 文件哈希（去重）──
def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()
def md5_bytes(b):
    return hashlib.md5(b).hexdigest()

# ── 收集 BASE_DIR 下已有 PDF 的哈希（避免重复下载）──
def existing_hashes(skip_top=("打车订单", "高速费", "纸质发票待分类")):
    s = set()
    for root, dirs, files in os.walk(BASE_DIR):
        top = os.path.relpath(root, BASE_DIR).split(os.sep)[0]
        if top in skip_top: dirs[:] = []; continue
        for f in files:
            if f.lower().endswith((".pdf", ".zip")):
                try: s.add(md5(os.path.join(root, f)))
                except OSError: pass
    return s

# ── 高德行程单：列定位解析（起终点竖排折叠也能正确重组）──
GD_HEADERS = ["序号", "服务商", "车型", "上车时间", "城市", "起点", "终点", "金额"]
def parse_gaode_itinerary(pdf_path, filename=""):
    """返回 [{'s':起点,'e':终点,'st':上车时间,'et':结束时间,'amt':金额}], 金额优先取文件名。"""
    import pdfplumber
    am = re.search(r"(\d+\.\d{2})元", filename)
    amt = am.group(1) if am else ""
    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[0]; words = page.extract_words(); text = page.extract_text() or ""
    mt = re.search(r"行程时间[：:]\s*(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})至(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})", text)
    o_start, o_end = (mt.group(1), mt.group(2)) if mt else ("", "")
    mn = re.search(r"共计(\d+)单", text); nrides = int(mn.group(1)) if mn else 1
    hw = [w for w in words if w["text"] in GD_HEADERS]
    hp = {}
    for w in hw: hp.setdefault(w["text"], (w["x0"] + w["x1"]) / 2)
    if nrides == 1 and all(h in hp for h in ["上车时间", "城市", "起点", "终点", "金额"]):
        htop = max(w["bottom"] for w in hw)
        cen = sorted(hp.items(), key=lambda x: x[1]); bd = []
        for i, (nm, cx) in enumerate(cen):
            lo = (cen[i-1][1] + cx) / 2 if i > 0 else -1e9
            hi = (cen[i+1][1] + cx) / 2 if i < len(cen) - 1 else 1e9
            bd.append((lo, hi, nm))
        cv = {nm: [] for _, _, nm in bd}
        for w in words:
            if w["top"] <= htop or w["text"] in GD_HEADERS: continue
            cx = (w["x0"] + w["x1"]) / 2
            for lo, hi, nm in bd:
                if lo <= cx < hi: cv[nm].append((round(w["top"]), w["x0"], w["text"])); break
        col = lambda nm, sep="": sep.join(t for _, _, t in sorted(cv[nm]))
        return [{"s": col("起点"), "e": col("终点"), "st": col("上车时间", " ") or o_start,
                 "et": o_end, "amt": amt}]
    # 回退：行内正则（多单或异常版式）
    rides = []
    for m in re.finditer(r"(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s+[一-龥]{1,3}[市州]\s+(.+?)\s+([\d.]+)\s*元", text):
        tk = m.group(3).strip().split()
        rides.append({"s": " ".join(tk[:-1]) if len(tk) >= 2 else m.group(3),
                      "e": tk[-1] if len(tk) >= 2 else "",
                      "st": f"{m.group(1)} {m.group(2)}", "et": o_end, "amt": m.group(4)})
    return rides or [{"s": "", "e": "", "st": o_start, "et": o_end, "amt": amt}]

# ── 里程按车费估算 ──
def est_km(amount):
    try: a = float(amount)
    except (TypeError, ValueError): return ""
    return round(max(1.0, a / 4.5), 1) if a <= 14 else round(3 + (a - 14) / 2.6, 1)
