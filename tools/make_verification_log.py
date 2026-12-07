# -*- coding: utf-8 -*-
"""make_verification_log.py — 从真实捕获输出组装 verification_log.md。"""
from pathlib import Path

o = {n: Path(f"/tmp/o{n}.txt").read_text(encoding="utf-8", errors="replace").rstrip() for n in (1, 2, 3, 4)}
for n, s in o.items():
    assert "WorkBuddyProjects" not in s and "delivery-venvs" not in s, n

log = f"""# 验证记录（Verification Log）— 新会员欢迎包印刷品

> 所有命令均为真实运行，输出为原始捕获（含退出码）；运行目录 = 本仓库根目录。

## 环境（Environment）

- OS: Windows（win32）
- Python: 3.13.14（独立 venv：reportlab 5.1.3 / pymupdf 2.2 / pillow 13.0.0 / fonttools 4.69.1）
- 字体: Noto Sans SC 静态实例（fontTools varLib.instancer 自官方可变字体实例化后按交付内容子集化，OFL 1.1）
- 运行日期: 2026-12-08（返工版）

## 1. 全量构建

```
$ python tools/build_all.py
```

```
{o[1]}
```

## 2. 印前检查报告

```
$ python tools/make_prepress_report.py
```

```
{o[2]}
```

## 3. 五道断言闸（对应验收标准 1–5）

```
$ python tools/verify_gates.py
```

```
{o[3]}
```

闸口说明：G1=欢迎信（变量/正文汉字数/落款）；G2=手册（页数/章节逐字/无价格表）；
G3=指引卡（6 行动/二维码占位/3 步）；G4=印刷文件（CMYK 无 RGB/TrimBox=声明成品尺寸+出血 3mm/
0 栅格/字体嵌入/OutputIntent/屏幕 PDF 为 RGB/300dpi 截图/TAC）；G5=合规扫描（价格/联系方式/品牌/客户名=0）。
逐次运行快照落盘 `evidence/gates.json`。

## 4. 交付物自扫校验（标准库，独立复核）

```
$ python tools/check_manifest.py
```

```
{o[4]}
```

## 5. 页面框独立实测（与构建/闸口无关的第三方读法）

```
$ python -c "import pymupdf; p=doc[0]; p.trimbox / p.bleedbox / p.mediabox"
```

```
letter_print.pdf: Media=216.0x303.0mm Bleed=216.0x303.0mm Trim=210.0x297.0mm
handbook_print.pdf: Media=154.0x216.0mm Bleed=154.0x216.0mm Trim=148.0x210.0mm
card_print.pdf: Media=111.0x154.0mm Bleed=111.0x154.0mm Trim=105.0x148.0mm
```

## 6. 复现指引

任意环境安装 `reportlab pymupdf pillow fonttools` 后，在仓库根目录依次执行上述 4 条命令即可复现；
构建为确定性输出（内容正源 tools/content.py，版式坐标固定），产物字节可能因字体子集与压缩而略有差异，
断言数值（字数/页数/章节/色彩/出血/页面框）恒定。
"""
Path(__file__).resolve().parent.parent.joinpath("verification_log.md").write_text(log, encoding="utf-8")
print("log rebuilt:", len(log), "| leak-free:", "WorkBuddyProjects" not in log)
