# 验证记录（Verification Log）— 新会员欢迎包印刷品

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
== cmd: python tools/build_all.py
BUILD OK
exit=0
```

## 2. 印前检查报告

```
$ python tools/make_prepress_report.py
```

```
== cmd: python tools/make_prepress_report.py
prepress_report OK -> assets/prepress/prepress_report.pdf
exit=0
```

## 3. 五道断言闸（对应验收标准 1–5）

```
$ python tools/verify_gates.py
```

```
== cmd: python tools/verify_gates.py
== verify_gates @ 2026-12-08T06:54:13 ==
python=3.13.14 pymupdf=2.2 pillow=13.0.0
platform=win32
[PASS] G1_letter: salutation_variable=True; sample_filled=True; body_cjk_chars=334 in 300..400=True; closing='会员空间平台运营团队' verbatim=True; letter_contact_hits=0=True; no_person_name_in_closing=True
[PASS] G2_handbook: pages=16 (12..16:True, %4==0:True); chapters==8:True; titles_verbatim_in_pdf_order=True; benefits_table(权益项/使用方式)=True; price_hits=0
[PASS] G3_card: guide_actions==6:6/6 verbatim; checkbox_elements=6; qr_placeholder=True; steps==3:3/3
[PASS] G4_print: letter_print.pdf: rgb_ops=0, cmyk_ops=50, raster_images=0, trim_equals_declared_and_bleed_3mm=True, fonts_embedded=True(4 refs), output_intent=True | handbook_print.pdf: rgb_ops=0, cmyk_ops=366, raster_images=0, trim_equals_declared_and_bleed_3mm=True, fonts_embedded=True(41 refs), output_intent=True | card_print.pdf: rgb_ops=0, cmyk_ops=64, raster_images=0, trim_equals_declared_and_bleed_3mm=True, fonts_embedded=True(6 refs), output_intent=True | screen_rgb: letter_screen.pdf: rgb_ops=25, cmyk_ops=0, handbook_screen.pdf: rgb_ops=183, cmyk_ops=0, card_screen.pdf: rgb_ops=32, cmyk_ops=0 | prepress_pngs=19 all@300dpi=True | TAC%={'navy': 166, 'cream': 28, 'accent': 152, 'ink': 83} max<=320:True
[PASS] G5_compliance: price_hits=0; contact_hits=0; brand_hits=0; client_name_leak=0
== 5/5 gates passed -> gates.json ==
exit=0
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
== cmd: python tools/check_manifest.py
== check_manifest ==
PASS M1_manifest_files_exist | files=23 missing=0; 300dpi_pngs=19==19
PASS M2_svg_valid_and_clean | svg_parsed=20/20; violations=0
PASS M3_structure_counts | pages16=True; chapters_ordered_verbatim=True; cover=True; back=True; actions=6/6; steps=3/3; qr_placeholder=True
PASS M4_pdf_integrity | letter_print.pdf: pdf_head=True, print_keys=True; handbook_print.pdf: pdf_head=True, print_keys=True; card_print.pdf: pdf_head=True, print_keys=True; letter_screen.pdf: pdf_head=True, print_keys=True; handbook_screen.pdf: pdf_head=True, print_keys=True; card_screen.pdf: pdf_head=True, print_keys=True
PASS M5_no_machine_identity | scanned=31 files; hits=0
== 5/5 checks passed ==
exit=0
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
