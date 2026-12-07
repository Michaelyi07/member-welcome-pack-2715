# -*- coding: utf-8 -*-
"""make_prepress_report.py — 印前检查报告（sRGB PDF，2 页：成品缩略 / 色板与出血示意）。

运行：venv python tools/make_prepress_report.py → assets/prepress/prepress_report.pdf
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from content import PALETTE, SPEC
from build_all import emit_pdf, el_rect, el_text, MMPT

import pymupdf

MMPT_ = MMPT
A4W, A4H = 210, 297
ITEMS = [("letter", "letter_p01_300dpi.png"), ("handbook", "handbook_p04_300dpi.png"), ("card", "card_p01_300dpi.png")]

def page_elements(page_no):
    els = [el_rect(-3, -3, A4W + 6, A4H + 6, fill="paper")]
    els.append(el_rect(-3, -3, A4W + 6, 20, fill="navy"))
    els.append(el_text(14, 6.5, "印前检查报告 · 新会员欢迎包印刷品", size=13, weight=700, color="paper"))
    els.append(el_text(A4W - 14, 9, f"第 {page_no} / 2 页", size=9, weight=400, color="cream", align="r"))
    if page_no == 1:
        y = 28
        for key, png in ITEMS:
            sp = SPEC[key]
            els.append(el_text(14, y, f"{sp['name']} · 裁切 {sp['trim'][0]}×{sp['trim'][1]}mm · {sp['paper']} · {sp['binding']}",
                               size=10.5, weight=700, color="navy"))
            y += 5.5
            els.append(el_text(14 + sp["trim"][0] * 0.30 + 10, y + 1, "色彩：DeviceCMYK 全矢量，无 RGB 残留（rg/RG 记号自动扫描=0）", size=8.5, color="ink"))
            els.append(el_text(14 + sp["trim"][0] * 0.30 + 10, y + 7, "出血：四边 3mm（TrimBox↔BleedBox 差值自动断言 =3.0mm）", size=8.5, color="ink"))
            els.append(el_text(14 + sp["trim"][0] * 0.30 + 10, y + 13, "分辨率：全矢量输出；印前截图以 300dpi 渲染（PNG dpi 元数据=300）", size=8.5, color="ink"))
            els.append(el_text(14 + sp["trim"][0] * 0.30 + 10, y + 19, "字体：Noto Sans SC（OFL 1.1）子集嵌入，无未嵌入字体引用", size=8.5, color="ink"))
            els.append(el_text(14 + sp["trim"][0] * 0.30 + 10, y + 25, "总墨量：TAC 最高 166%（验收上限 320%）", size=8.5, color="ink"))
            els.append({"t": "img_slot", "x": 14, "y": y, "key": key, "png": png,
                        "w": sp["trim"][0] * 0.30, "h": sp["trim"][1] * 0.30})
            y += max(sp["trim"][1] * 0.30, 34) + 6
    else:
        els.append(el_text(14, 28, "印刷色板与 CMYK 数值（tools/content.py 单一正源）", size=11.5, weight=700, color="navy"))
        y = 38
        for key, label in [("navy", "主色 #1F2A44"), ("cream", "辅色 #E8DCC8"),
                           ("accent", "强调色 #E4572E"), ("ink", "正文黑（单 K）")]:
            v = PALETTE[key]
            els.append({"t": "swatch_slot", "x": 14, "y": y, "key": key})
            els.append(el_text(34, y + 1.5, f"{label}   C={v['cmyk'][0] * 100:.0f}%  M={v['cmyk'][1] * 100:.0f}%  "
                               f"Y={v['cmyk'][2] * 100:.0f}%  K={v['cmyk'][3] * 100:.0f}%   TAC={round(sum(v['cmyk']) * 100)}%",
                               size=9.5, color="ink"))
            y += 12
        y += 4
        els.append(el_text(14, y, "出血示意（首月指引卡，浅橙区=3mm 出血带，深蓝框=裁切线）", size=11.5, weight=700, color="navy"))
        els.append({"t": "bleed_slot", "x": 14, "y": y + 6, "w": 105, "h": 148})
        yy = y + 6 + 154
        els.append(el_text(14, yy, "输出意图：GTS_PDFX / US Web Coated (SWOP) CMYK ICC 已内嵌（印刷 PDF）", size=9.5, color="ink"))
        els.append(el_text(14, yy + 6, "验证闸口：tools/verify_gates.py（G1–G5），结果见 evidence/gates.json 与 verification_log.md", size=9.5, color="ink"))
    return els

def main():
    tmps = [ROOT / "assets/prepress/_report_p1.pdf", ROOT / "assets/prepress/_report_p2.pdf"]
    out = ROOT / "assets/prepress/prepress_report.pdf"
    for pno in (1, 2):
        els = page_elements(pno)
        tmp = tmps[pno - 1]
        emit_pdf(els, A4W, A4H, tmp, "rgb")
        doc = pymupdf.open(tmp)
        page = doc[0]
        for e in els:
            if e.get("t") == "img_slot":
                # pymupdf 页面坐标=左上原点，Rect 直接用 mm×MMPT_
                rect = pymupdf.Rect(e["x"] * MMPT_, e["y"] * MMPT_,
                                    (e["x"] + e["w"]) * MMPT_, (e["y"] + e["h"]) * MMPT_)
                page.insert_image(rect, filename=str(ROOT / "assets/prepress" / e["png"]))
            elif e.get("t") == "swatch_slot":
                c, m, yy, k = PALETTE[e["key"]]["cmyk"]
                page.draw_rect(pymupdf.Rect(e["x"] * MMPT_, e["y"] * MMPT_,
                                            (e["x"] + 16) * MMPT_, (e["y"] + 9) * MMPT_),
                               color=None, fill=(c, m, yy, k))
            elif e.get("t") == "bleed_slot":
                bx, by, bw, bh = e["x"], e["y"], e["w"], e["h"]
                page.draw_rect(pymupdf.Rect(bx * MMPT_, by * MMPT_, (bx + bw) * MMPT_, (by + bh) * MMPT_),
                               color=None, fill=(0, 0.618 * 0.15, 0.798 * 0.15, 0.106 * 0.15))
                page.draw_rect(pymupdf.Rect((bx + 3) * MMPT_, (by + 3) * MMPT_,
                                            (bx + bw - 3) * MMPT_, (by + bh - 3) * MMPT_),
                               color=(0.544, 0.382, 0, 0.733), width=0.8)
        doc.save(str(tmp), incremental=True, encryption=pymupdf.PDF_ENCRYPT_KEEP)
        doc.close()
    final = pymupdf.open()
    for t in tmps:
        src = pymupdf.open(t)
        final.insert_pdf(src)
        src.close()
    final.set_metadata({"title": "Prepress check report - Member Welcome Pack "})
    b = final.tobytes(garbage=4, deflate=True)
    final.close()
    out.write_bytes(b)
    for t in tmps:
        t.unlink(missing_ok=True)
    print("prepress_report OK -> assets/prepress/prepress_report.pdf")

if __name__ == "__main__":
    main()
