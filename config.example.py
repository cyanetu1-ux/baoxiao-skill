# -*- coding: utf-8 -*-
"""
报销整理 配置文件模板。
用法：复制成 config.py，填好后所有脚本会自动读取。
（config.py 已在 .gitignore，授权码不会外泄）
"""

# ── 邮箱（QQ 邮箱 IMAP，授权码不是登录密码，在 设置→账户 里生成）──
QQ_EMAIL  = "你的QQ号@qq.com"
AUTH_CODE = "你的IMAP授权码"          # 同一个授权码也能用于 SMTP

# ── 工作根目录（所有申请单文件夹的父目录）──
BASE_DIR = "/Users/你的用户名/Desktop/报销整理"

# ── 合思导入模板（在合思下载的空模板，脚本会复制它来填）──
TEMPLATE_XLSX = "/Users/你的用户名/Downloads/数据导入模板.xlsx"

# ── 公司发票抬头税号（用于高速费等发票的税号校验，防止开错税号的票混入）──
CORRECT_TAX = "91XXXXXXXXXXXXXXXX"   # 填你公司的统一社会信用代码 / 税号

# ── 出差/申请单清单：folder=文件夹名，start/end=出差日期范围，cities=该程经过的城市关键词 ──
# 脚本按「发票里的实际乘车日期落在 start~end 之间 + 城市命中 cities」来归类。
# 城市要把途经站点的城市都写上（含火车站/机场所在城市），匹配更准。
TRIPS = [
    {"folder": "0108-0111_城市A_出差事由",
     "start": "2026-01-08", "end": "2026-01-11",
     "cities": ["城市A", "途经城市1", "途经城市2"]},
    {"folder": "0119-0120_城市B_出差事由",
     "start": "2026-01-19", "end": "2026-01-20",
     "cities": ["城市B", "途经城市1", "途经城市2"]},
    # … 按同样格式继续添加你的每一段出差 …
]

# ── IMAP 里要扫的文件夹（INBOX 必扫；若发票被分到了别的文件夹，把它的 IMAP 名也加进来）──
# QQ 邮箱自定义文件夹名是 Modified UTF-7 编码，可先用 scripts/list_folders.py 列出来再粘贴。
IMAP_FOLDERS = ["INBOX"]

# ── 各类发票邮件的发件人/关键词特征（一般不用改）──
SENDERS = {
    "taxi":    "itinerary@ridesharing.amap.com",   # 高德打车
    "railway": "12306@rails.com.cn",               # 12306 铁路
    "toll":    "96533@unitollmail",                # 粤通卡 高速费
}
