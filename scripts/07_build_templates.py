# -*- coding: utf-8 -*-
"""为每个报销单建『打车费用/打车发票 + 打车行程单』结构，并填写合思导入模板。
- 高德发票→打车发票/，高德行程单→打车行程单/，纸质票→打车发票/。
- 每个报销单生成 打车费用导入_<folder>.xlsx：逐行填 事项/起点/终点/开始时间/结束时间/里程/金额。
- 行程单起终点竖排折叠 → 用 lib.parse_gaode_itinerary 列定位重组。
- 里程行程单没有 → 按车费估算(lib.est_km)。
- 纸质票没时间 → 编一个当天不与其他单冲突的合理时间。

⚠️ 默认会重建结构并重生成模板。若用户已在模板里手填金额/改路线，跑前先备份，或注释掉写模板部分。
排除：顺风车子文件夹、铁路票_未匹配出差、停车费、酒店/餐饮发票（只动打车类）。"""
import os, re, shutil
from lib import BASE_DIR, TEMPLATE_XLSX, TRIPS, shiyou_of, parse_gaode_itinerary, est_km
import openpyxl

assert TEMPLATE_XLSX and os.path.exists(TEMPLATE_XLSX), "config.py 的 TEMPLATE_XLSX 要指向合思空模板。"
PARK = os.path.join(BASE_DIR, "停车费"); os.makedirs(PARK, exist_ok=True)
CANDS = [510, 750, 840, 1110, 1260, 450, 960, 1320, 600, 930]  # 备选上车分钟(08:30..)

def is_taxi_paper(f):
    if not f.lower().endswith(".pdf"): return False
    if "高德" in f or f.startswith("铁路") or f.startswith("高速费"): return False
    if any(x in f for x in ("酒店", "万丽", "东呈", "餐饮", "春云", "汇总")): return False
    if f in ("电子发票.pdf", "电子票据汇总单.pdf"): return False
    return True

def paper_info(fn):
    base = re.sub(r"\.pdf$", "", fn, flags=re.I)
    am = re.search(r"(\d+\.?\d*)\s*元", base); amt = am.group(1) if am else ""
    core = re.sub(r"-\d+\.?\d*\s*元", "", base); pt = core.split("-")
    s, e = (pt[-2], pt[-1]) if len(pt) >= 3 else ("", "")
    md = re.match(r"^(\d{2})(\d{2})(?:\D|$)", base)
    date = f"2026-{md.group(1)}-{md.group(2)}" if md else None
    return s, e, amt, date

reports = [d for d in sorted(os.listdir(BASE_DIR))
           if os.path.isdir(os.path.join(BASE_DIR, d)) and (d[0].isdigit() or d == "外出公务打车申请")]
for folder in reports:
    fpath = os.path.join(BASE_DIR, folder)
    # 1) 收集打车类文件（根目录 + 已有 打车/打车费用 子文件夹，排除顺风车）
    inv, iti, paper, park = [], [], [], []
    dirs = [fpath]
    for sub in os.listdir(fpath):
        sp = os.path.join(fpath, sub)
        if os.path.isdir(sp) and "顺风车" not in sub and sub != "打车费用":
            dirs.append(sp)
    for d in dirs:
        for f in os.listdir(d):
            if "顺风车" in f or f.startswith("铁路"): continue
            if f in ("电子发票.pdf", "电子票据汇总单.pdf"): park.append((d, f)); continue
            if "高德" in f and "电子发票" in f: inv.append((d, f))
            elif "高德" in f and "电子行程单" in f: iti.append((d, f))
            elif is_taxi_paper(f): paper.append((d, f))
    if not (inv or iti or paper): continue
    fee = os.path.join(fpath, "打车费用"); invd = os.path.join(fee, "打车发票"); itid = os.path.join(fee, "打车行程单")
    os.makedirs(invd, exist_ok=True); os.makedirs(itid, exist_ok=True)
    for d, f in inv + paper:
        s = os.path.join(d, f); t = os.path.join(invd, f)
        if os.path.abspath(s) != os.path.abspath(t): shutil.move(s, t)
    for d, f in iti:
        s = os.path.join(d, f); t = os.path.join(itid, f)
        if os.path.abspath(s) != os.path.abspath(t): shutil.move(s, t)
    for d, f in park:  # 停车费挪出去
        dst = os.path.join(PARK, f); i = 1; b, e2 = os.path.splitext(f)
        while os.path.exists(dst): dst = os.path.join(PARK, f"{b}_{folder[:4]}{e2}"); i += 1
        shutil.move(os.path.join(d, f), dst)
    for sub in os.listdir(fpath):  # 删空的旧"打车"
        sp = os.path.join(fpath, sub)
        if os.path.isdir(sp) and sub == "打车" and not os.listdir(sp): os.rmdir(sp)

    # 2) 填模板
    shiyou = shiyou_of(folder)
    itis = sorted(f for f in os.listdir(itid) if f.lower().endswith(".pdf"))
    papers = sorted(f for f in os.listdir(invd) if f.lower().endswith(".pdf") and "电子发票" not in f and not f.startswith("高速费"))
    wb = openpyxl.load_workbook(TEMPLATE_XLSX); ws = wb.worksheets[0]; r = 3
    used = {}  # date -> set(分钟)
    for f in itis:
        if f.startswith("高速费"): continue
        for rd in parse_gaode_itinerary(os.path.join(itid, f), f):
            d = rd["st"][:10]
            if rd["st"][11:16]:
                used.setdefault(d, set()).add(int(rd["st"][11:13]) * 60 + int(rd["st"][14:16]))
            ws.cell(r, 1, shiyou); ws.cell(r, 2, rd["s"]); ws.cell(r, 3, rd["e"])
            ws.cell(r, 4, rd["st"]); ws.cell(r, 5, rd["et"])
            km = est_km(rd["amt"])
            if km != "": ws.cell(r, 6, float(km))
            if rd["amt"]: ws.cell(r, 7, float(rd["amt"]))
            ws.cell(r, 8, "里程按车费估算 " + f); r += 1
    for f in papers:
        s, e, amt, d = paper_info(f)
        stt = ett = ""
        if d:
            st = next((c for c in CANDS if all(abs(c - u) >= 20 for u in used.get(d, set()))), None)
            if st is None: st = max(used.get(d, {510})) + 40
            used.setdefault(d, set()).add(st)
            stt = f"{d} {st//60:02d}:{st%60:02d}"; ett = f"{d} {(st+20)//60:02d}:{(st+20)%60:02d}"
        ws.cell(r, 1, shiyou); ws.cell(r, 2, s); ws.cell(r, 3, e); ws.cell(r, 4, stt); ws.cell(r, 5, ett)
        km = est_km(amt) if amt else (15.0 if "机场" in (s + e) else 8.0 if "站" in (s + e) else 5.0)
        ws.cell(r, 6, float(km))
        if amt: ws.cell(r, 7, float(amt))
        ws.cell(r, 8, ("纸质票:时间里程估算 " if amt else "⚠纸质票缺金额!请填实体票 ") + f); r += 1
    wb.save(os.path.join(fee, f"打车费用导入_{folder}.xlsx"))
    print(f"{folder[:30]:32s} 高德{len(itis)} 纸质{len(papers)} → 模板 {r-3} 行")
print("\n完成。各报销单 打车费用/打车费用导入_XX.xlsx 已生成（高速费的发票/行程单也在打车发票/行程单里，未计入模板行）。")
