# 报销整理 skill

出差报销发票自动整理流水线。先读 **SKILL.md**（总控/工作流），细节看 **references/PRD.md**。

## 快速开始
1. `cp config.example.py config.py` 并填好（邮箱授权码、BASE_DIR、合思模板、税号、TRIPS）
2. `pip3 install pdfplumber openpyxl easyocr pymupdf`
3. 按顺序跑 `scripts/01..08`（见 SKILL.md）

## 安装为 Claude skill
把整个 `报销整理_skill/` 文件夹放进你的 skills 目录即可（SKILL.md 的 frontmatter 已配好触发描述）。
