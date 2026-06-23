# 报销整理 skill

出差报销发票自动整理流水线。先读 **SKILL.md**（总控/工作流），细节看 **references/PRD.md**。

## 环境要求
- Python 3.8+（macOS 自带 `python3` 即可）

## 快速开始
1. 装核心依赖（处理电子发票，体积小）：
   ```bash
   pip3 install -r requirements.txt
   ```
2. 复制配置并填好：
   ```bash
   cp config.example.py config.py
   ```
   填邮箱授权码、`BASE_DIR`、合思模板路径、公司税号、`TRIPS` 出差清单。
3. 按顺序跑脚本（见 SKILL.md）：
   ```bash
   python3 scripts/01_list_imap_folders.py   # 第1步…直到 08
   ```

## 可选：识别纸质票（OCR）
只有当你有**纸质出租车票照片/扫描件**需要识别（`scripts/05_paper.py`）时，才需要额外装 OCR 依赖：
```bash
pip3 install -r requirements-ocr.txt
```
> ⚠️ `easyocr` 会拖入 PyTorch（约 1GB+，首次运行还会下载模型）。只处理电子发票（高德 / 12306 / 高速费）的话**不用装**。

## 安装为 Claude skill
把整个 `报销整理_skill/` 文件夹放进你的 skills 目录即可（SKILL.md 的 frontmatter 已配好触发描述）。装好后对 Claude 说「帮我整理这堆出差发票」即可自动驱动。

## 依赖一览
| 库 | 用途 | 必装 |
|---|---|---|
| `pdfplumber` | 解析电子发票 PDF | ✅ |
| `openpyxl` | 填合思（汇联易）Excel 模板 | ✅ |
| `easyocr` | 识别纸质票照片（重，含 PyTorch） | 仅 OCR |
| `pymupdf` | 处理扫描件/图片 | 仅 OCR |
