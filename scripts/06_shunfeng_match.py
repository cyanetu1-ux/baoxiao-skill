# -*- coding: utf-8 -*-
"""顺风车凑票。顺风车没有正规发票→用其他『非出差』打车发票按金额凑到≈顺风车金额。
做法：在 外出公务打车申请/打车费用/打车发票 里子集求和，找最接近每个顺风车金额的组合，
把这些凑票发票(+行程单)移进对应『XX顺风车』子文件夹，并写 ★凑票说明。

用法：python3 06_shunfeng_match.py
脚本会先列出各报销单下的『顺风车行程单』(文件名含 顺风车)及其金额，再自动凑票。
被拿去凑票的发票就从 外出公务 移走（不能再在那报销）。"""
import os, re, shutil
from itertools import combinations
from lib import BASE_DIR

OW_INV = os.path.join(BASE_DIR, "外出公务打车申请", "打车费用", "打车发票")
OW_ITI = os.path.join(BASE_DIR, "外出公务打车申请", "打车费用", "打车行程单")

# 1) 找各报销单里的顺风车行程单（待凑票的目标）
targets = []  # (顺风车行程单所在子文件夹绝对路径, 目标金额)
for folder in os.listdir(BASE_DIR):
    fp = os.path.join(BASE_DIR, folder)
    if not os.path.isdir(fp): continue
    for sub in os.listdir(fp):
        sp = os.path.join(fp, sub)
        if os.path.isdir(sp) and "顺风车" in sub:
            for f in os.listdir(sp):
                if "顺风车" in f and "行程单" in f and f.endswith(".pdf"):
                    m = re.search(r"(\d+\.\d{2})", f)
                    if m: targets.append((sp, float(m.group(1))))
if not targets:
    print("没找到顺风车行程单（文件名含『顺风车』『行程单』）。"); raise SystemExit

# 2) 非出差发票池
pool = []
if os.path.isdir(OW_INV):
    for f in os.listdir(OW_INV):
        if "高德" in f and "发票" in f and "行程单" not in f:
            m = re.search(r"(\d+\.\d{2})元", f)
            if m: pool.append((float(m.group(1)), f))

def best_subset(target, used, maxn=4):
    avail = [(a, f) for a, f in pool if f not in used]
    best = None
    for n in range(1, maxn + 1):
        for combo in combinations(avail, n):
            d = abs(sum(a for a, _ in combo) - target)
            if best is None or d < best[0]: best = (d, sum(a for a, _ in combo), combo)
        if best and best[0] < 0.5: break
    return best

used = set()
for sp, tgt in sorted(targets, key=lambda x: -x[1]):  # 大额先凑，省得被小额抢走
    b = best_subset(tgt, used)
    if not b: print(f"  ⚠️ ¥{tgt} 凑不出（发票池不够）"); continue
    _, s, combo = b
    print(f"【{os.path.basename(sp)}】目标¥{tgt} → 凑出¥{s:.2f}(差{s-tgt:+.2f})")
    note = [f"顺风车¥{tgt}无正规发票，用以下非出差打车发票凑数(合计¥{s:.2f}):"]
    for a, f in sorted(combo, reverse=True):
        print(f"     ¥{a:6.2f}  {f[:40]}")
        note.append(f"  ¥{a:.2f}  {f}")
        used.add(f)
        # 发票+行程单一起移进顺风车子文件夹
        for srcdir in (OW_INV, OW_ITI):
            cand = f if srcdir == OW_INV else f.replace("电子发票", "电子行程单")
            sp_src = os.path.join(srcdir, cand)
            if os.path.exists(sp_src): shutil.move(sp_src, os.path.join(sp, cand))
    with open(os.path.join(sp, "★凑票说明.txt"), "w", encoding="utf-8") as w:
        w.write("\n".join(note) + "\n")
print("\n完成。凑票发票已移入各顺风车子文件夹（不再在外出公务重复报销）。")
