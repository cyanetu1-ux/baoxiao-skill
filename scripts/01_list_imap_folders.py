# -*- coding: utf-8 -*-
"""列出 QQ 邮箱所有 IMAP 文件夹（含中文文件夹的编码名+解码名）。
若发票被收进了某个自定义文件夹，把它的『编码名』填进 config.py 的 IMAP_FOLDERS。"""
from lib import imap_login, imap_utf7_decode
import re

m = imap_login()
typ, folders = m.list()
print(f"共 {len(folders)} 个文件夹：\n")
for f in folders:
    s = f.decode("utf-8", "ignore")
    name = re.search(r'"([^"]*)"\s*$', s)
    if name:
        raw = name.group(1)
        print(f"  编码名: {raw}")
        print(f"  显示名: {imap_utf7_decode(raw)}\n")
m.logout()
