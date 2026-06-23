# -*- coding: utf-8 -*-
"""对账 + 汇总。每个报销单核：打车发票数==行程单数、金额合计是否相等。
按车费金额汇总各报销单可报销额、总计。读不出金额的纸质票单独列出待手填。
（缺失项标记建议人工确认后再打，这里只做只读对账，不自动改文件。）"""
import os, re
from lib import BASE_DIR, TRIPS
import pdfplumber

def amt_in_name(fn):
    m = re.search(r"(\d+\.\d{2})\s*元", fn)
    return float(m.group(1)) if m else None

def amt_in_pdf(path):
    try:
        with pdfplumber.open(path) as pdf:
            t = "\n".join(p.extract_text() or "" for p in pdf.pages)
    except Exception:
        return None
    for pat in (r"价税合计.*?[（(]小写[)）]\s*[¥￥]?\s*(\d+\.\d{2})",
                r"[（(]小写[)）]\s*[¥￥](\d+\.\d{2})", r"合\s*计\s*[¥￥](\d+\.\d{2})"):
        m = re.search(pat, t)
        if m: return float(m.group(1))
    nums = [float(x) for x in re.findall(r"[¥￥](\d+\.\d{2})", t)]
    return max(nums) if nums else None

grand = 0.0; paper_noamt = []
print("=" * 70)
print(f"{'报销单':32s} 打车发票/行程单  金额合计")
print("=" * 70)
for folder in sorted(os.listdir(BASE_DIR)):
    fee = os.path.join(BASE_DIR, folder, "打车费用")
    if not os.path.isdir(fee): continue
    invd = os.path.join(fee, "打车发票"); itid = os.path.join(fee, "打车行程单")
    invs = [f for f in os.listdir(invd) if f.lower().endswith(".pdf")] if os.path.isdir(invd) else []
    itis = [f for f in os.listdir(itid) if f.lower().endswith(".pdf")] if os.path.isdir(itid) else []
    # 高德对：发票数 vs 行程单数（不含高速费各自配对，单列）
    gd_inv = [f for f in invs if "电子发票" in f]
    gd_iti = [f for f in itis if "电子行程单" in f]
    # 金额合计：高德按文件名 + 纸质按文件名/PDF
    total = 0.0
    for f in invs:
        if f.startswith("高速费") or "电子发票" in f or "电子行程单" in f:
            a = amt_in_name(f)
            if a and ("电子发票" in f or f.startswith("高速费")): total += a
        else:  # 纸质
            a = amt_in_name(f) or amt_in_pdf(os.path.join(invd, f))
            if a: total += a
            else: paper_noamt.append(f"{folder}/{f}")
    grand += total
    flag = "✓" if len(gd_inv) == len(gd_iti) else "⚠️不齐"
    print(f"{folder[:30]:32s} {len(gd_inv):2d}/{len(gd_iti):<2d} {flag:8s} ¥{total:,.2f}")

print("=" * 70)
print(f"{'打车费用合计(估)':32s}                ¥{grand:,.2f}")
if paper_noamt:
    print(f"\n⚠️ {len(paper_noamt)} 张纸质票读不出金额，请在文件名加 -金额元 后重跑：")
    for p in paper_noamt: print(f"   {p}")
print("\n提示：火车票(铁路_*)、高速费(高速费_*)也在打车发票/行程单里，"
      "酒店/餐饮/停车另算；完整可报销额请把这些一并相加。")
