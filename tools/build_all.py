# -*- coding: utf-8 -*-
"""build_all.py — 新会员欢迎包交付 全量构建：SVG 母版 + 印刷 PDF(CMYK) + 屏幕 PDF(RGB) + 印前截图。

单一元素模型（layout_* 函数）→ 两个发射器（SVG / reportlab），保证母版与 PDF 同源。
运行环境：D:/tmp/delivery-venvs/2715（独立 venv，reportlab+pymupdf+PIL）。
"""
from __future__ import annotations

import html
import os
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from content import *  # noqa: F401,F403
import content as C

from reportlab.lib.colors import CMYKColor, Color
from reportlab.pdfgen import canvas as rl_canvas

MMPT = 72.0 / 25.4  # mm -> pt

# ---------------------------------------------------------------- text helpers
def wrap_cjk(s: str, max_units: float) -> list[str]:
    """按字符宽度贪心换行：CJK/全角标点=1，ASCII=0.5。"""
    lines, cur, cur_w = [], "", 0.0
    for ch in s:
        w = 0.5 if ord(ch) < 0x2E80 else 1.0
        if cur_w + w > max_units and cur:
            lines.append(cur)
            cur, cur_w = ch, w
        else:
            cur += ch
            cur_w += w
    if cur:
        lines.append(cur)
    return lines

def baseline_y(y_top: float, size_pt: float) -> float:
    return y_top + size_pt * 0.82 * C.PT

# ---------------------------------------------------------------- element model
def el_rect(x, y, w, h, fill=None, tint=None, stroke=None, sw=0.0, r=0.0, dash=None):
    return {"t": "rect", "x": x, "y": y, "w": w, "h": h, "fill": fill, "tint": tint,
            "stroke": stroke, "sw": sw, "r": r, "dash": dash}

def el_line(x1, y1, x2, y2, color="navy", sw=0.4, dash=None):
    return {"t": "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "color": color, "sw": sw, "dash": dash}

def el_text(x, y, s, size=10.5, weight=400, color="ink", align="l"):
    return {"t": "text", "x": x, "y": y, "s": s, "size": size, "weight": weight, "color": color, "align": align}

def el_cbox(x, y, size=5.0):
    return {"t": "cbox", "x": x, "y": y, "s": size}

def el_qr(x, y, size):
    return {"t": "qr", "x": x, "y": y, "s": size}

def visual_hex(color_key: str, tint_k: float | None, hexval: str | None = None) -> str:
    if hexval:
        return hexval
    base = C.PALETTE[color_key]["hex"] if color_key in C.PALETTE else color_key  # 允许直接传 hex
    if not tint_k:
        return base
    rgb = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(v + (255 - v) * (1 - tint_k)):02X}" for v in rgb)

# ---------------------------------------------------------------- layouts
M = 20.0  # letter margin mm

def letter_elements(template: bool):
    els = []
    els.append(el_rect(-3, -3, C.LETTER_W + 6, C.LETTER_H + 6, fill="paper"))
    # 顶栏（出血满铺）
    els.append(el_rect(-3, -3, C.LETTER_W + 6, 33, fill="navy"))
    els.append(el_rect(-3, 27, C.LETTER_W + 6, 1.2, fill="accent"))
    els.append(el_text(M, 12.6, C.LABEL, size=17, weight=700, color="paper"))
    els.append(el_text(M, 22, "新会员欢迎包 · 欢迎信", size=9.5, weight=500, color="cream"))
    els.append(el_text(C.LETTER_W - M, 17.5, "MEMBERSHIP SPACE PLATFORM", size=7.5,
                       weight=400, color="cream", align="r"))
    # 日期占位
    els.append(el_text(C.LETTER_W - M, 42, "{{send_date}}（发信日期，占位）" if template else "示例日期（虚构）",
                       size=9, weight=400, color="ink", align="r"))
    # 称呼（变量）
    els.append(el_text(M, 58, C.LETTER_SALUTATION_TPL if template else C.LETTER_SALUTATION_SAMPLE,
                       size=12.5, weight=700, color="navy"))
    # 正文（换行后按行发射；正文汉字数口径只计 LETTER_BODY 原文，换行不改字数）
    body_chars = 44  # 11pt × 170mm 行宽
    y = 68
    for para in C.LETTER_BODY:
        for ln in wrap_cjk(para, body_chars):
            els.append(el_text(M, y, ln, size=11, weight=400, color="ink"))
            y += 6.7
        y += 3.2
    # 三步强调线（视觉，非正文字数构成）
    y += 2
    els.append(el_rect(M, y, 170, 0.5, fill="cream_t50"))
    y += 6
    els.append(el_text(M, y, "备查：《会员权益手册》A5 · 首月指引卡 A6（随信附上）", size=9, weight=500, color="navy"))
    # 落款（右对齐，无人名无联系方式）
    els.append(el_text(C.LETTER_W - M, C.LETTER_H - 55, C.LETTER_CLOSE, size=11.5, weight=700, color="navy", align="r"))
    els.append(el_text(C.LETTER_W - M, C.LETTER_H - 48, "即日", size=9.5, weight=400, color="ink", align="r"))
    # 底部规格条
    els.append(el_rect(-3, C.LETTER_H - 14, C.LETTER_W + 6, 17, fill="cream_t50"))
    els.append(el_line(M, C.LETTER_H - 14, C.LETTER_W - M, C.LETTER_H - 14, color="navy_t25", sw=0.3))
    els.append(el_text(M, C.LETTER_H - 9.2, "会员空间平台 · 新会员欢迎包印刷品 · A4 80g 胶版纸 · CMYK / 3mm 出血 / 300dpi",
                       size=7.5, weight=400, color="navy"))
    return els

def _chrome(els, page_no, chapter=None):
    """内页公共装饰：页眉细线 + 页码 + 底部辅色条。"""
    els.append(el_rect(-3, -3, C.BOOK_W + 6, C.BOOK_H + 6, fill="paper"))
    els.append(el_rect(-3, C.BOOK_H - 6, C.BOOK_W + 6, 9, fill="cream_t50"))
    els.append(el_text(C.BOOK_W / 2, C.BOOK_H - 4.2, str(page_no), size=8, weight=400, color="navy", align="c"))
    els.append(el_text(12, 8, C.LABEL, size=7.5, weight=500, color="navy_t25"))
    if chapter:
        idx = C.CHAPTERS.index(chapter) + 1
        els.append(el_text(C.BOOK_W - 12, 8, f"{idx:02d} {chapter}", size=7.5, weight=400, color="navy_t25", align="r"))
    els.append(el_line(12, 10.2, C.BOOK_W - 12, 10.2, color="navy_t25", sw=0.3))

def handbook_page_elements(page_no: int):
    els = []
    ch = None
    for c, p in C.CHAPTER_PAGES.items():
        if page_no == p:
            ch = C.CHAPTERS[c - 1]
    if page_no == 1:  # 封面
        els.append(el_rect(-3, -3, C.BOOK_W + 6, C.BOOK_H + 6, fill="navy"))
        els.append(el_rect(-3, 150, C.BOOK_W + 6, 2.2, fill="accent"))
        els.append(el_text(16, 92, C.LABEL, size=26, weight=700, color="paper"))
        els.append(el_text(16, 106, "新会员权益手册", size=16, weight=500, color="cream"))
        els.append(el_text(16, 160, "会员空间平台 · 面向会员企业的产业资源连接平台", size=9.5, weight=400, color="cream"))
        els.append(el_text(16, 190, "A5 148×210mm · 骑马钉 · 16P", size=8.5, weight=400, color="cream_t50"))
        els.append(el_text(16, 196, "随新会员欢迎包发放 · 内容为虚构示例", size=8.5, weight=400, color="cream_t50"))
        return els
    if page_no == 16:  # 封底
        els.append(el_rect(-3, -3, C.BOOK_W + 6, C.BOOK_H + 6, fill="navy"))
        els.append(el_rect(16, 74, 9, 9, fill="navy", stroke="paper", sw=0.5))
        els.append(el_rect(27, 74, 9, 9, fill="cream"))
        els.append(el_rect(38, 74, 9, 9, fill="accent"))
        els.append(el_text(16, 96, C.LABEL, size=18, weight=700, color="paper"))
        els.append(el_text(16, 106, "会员权益手册 · 会员空间平台运营团队", size=9.5, weight=400, color="cream"))
        els.append(el_text(16, 118, C.DISCLAIMER, size=7.5, weight=400, color="cream_t50"))
        els.append(el_text(16, 186, "印刷：A5 128g 铜版纸 · 骑马钉 16P · CMYK / 3mm 出血 / 300dpi", size=7.5, weight=400, color="cream_t50"))
        return els
    _chrome(els, page_no)
    if ch:  # 章首页：大编号 + 章题
        idx = C.CHAPTERS.index(ch) + 1
        els.append(el_text(14, 30, f"{idx:02d}", size=30, weight=700, color="accent"))
        els.append(el_text(14, 42, ch, size=16, weight=700, color="navy"))
        els.append(el_line(14, 45.5, C.BOOK_W - 14, 45.5, color="navy", sw=0.6))
        y = 54
    else:
        y = 18
    blocks = C.CHAPTER_BODY.get(ch, {}).get(page_no)
    if not blocks:
        return els
    for blk in blocks:
        kind, val = blk[0], blk[1]
        if kind == "faq":
            val = (blk[1], blk[2])
        if kind == "h2":
            els.append(el_rect(14, y + 1.2, 2.6, 2.6, fill="accent"))
            els.append(el_text(19.5, y, val, size=11.5, weight=700, color="navy"))
            y += 8.5
        elif kind == "lead":
            for ln in wrap_cjk(val, 32):
                els.append(el_text(14, y, ln, size=10.5, weight=500, color="navy"))
                y += 6.2
            y += 3
        elif kind == "p":
            for ln in wrap_cjk(val, 33):
                els.append(el_text(14, y, ln, size=9.5, weight=400, color="ink"))
                y += 5.6
            y += 2.6
        elif kind == "note":
            els.append(el_rect(14, y - 3, C.BOOK_W - 28, 8.5, fill="cream_t50"))
            els.append(el_text(17, y, val, size=8.5, weight=400, color="navy"))
            y += 10
        elif kind == "faq":
            q, a = val
            els.append(el_text(14, y, "Q · " + q, size=10, weight=700, color="navy"))
            y += 6
            for ln in wrap_cjk("A · " + a, 32):
                els.append(el_text(14, y, ln, size=9.5, weight=400, color="ink"))
                y += 5.6
            y += 3.4
        elif kind == "table":
            rows = [("权益项", "使用方式")] + list(C.BENEFITS_TABLE)
            colw = (44, C.BOOK_W - 28 - 44)
            rh = 10.5
            for ri, (a, b) in enumerate(rows):
                yy = y + ri * rh
                if ri == 0:
                    els.append(el_rect(14, yy, C.BOOK_W - 28, rh, fill="navy"))
                    ca, cb, wa, wb, sa = "paper", "paper", 700, 700, 9.5
                else:
                    if ri % 2 == 0:
                        els.append(el_rect(14, yy, C.BOOK_W - 28, rh, fill="cream_t50"))
                    ca, cb, wa, wb, sa = "navy", "ink", 500, 400, 9
                els.append(el_line(14, yy + rh, C.BOOK_W - 14, yy + rh, color="navy_t25", sw=0.3))
                for ln in wrap_cjk(a, 9)[:1]:
                    els.append(el_text(17, yy + 3.4, ln, size=sa, weight=wa, color=ca))
                for ln in wrap_cjk(b, 22)[:1]:
                    els.append(el_text(14 + colw[0] + 3, yy + 3.4, ln, size=sa, weight=wb, color=cb))
            y += len(rows) * rh + 4
        elif kind == "table2":
            rows = list(val)
            colw = (40, C.BOOK_W - 28 - 40)
            rh = 10
            for ri, (a, b) in enumerate(rows):
                yy = y + ri * rh
                if ri % 2 == 0:
                    els.append(el_rect(14, yy, C.BOOK_W - 28, rh, fill="accent_t10"))
                els.append(el_line(14, yy + rh, C.BOOK_W - 14, yy + rh, color="navy_t25", sw=0.3))
                els.append(el_text(17, yy + 3.2, a, size=9, weight=700, color="navy"))
                for ln in wrap_cjk(b, 23)[:1]:
                    els.append(el_text(14 + colw[0] + 3, yy + 3.2, ln, size=9, weight=400, color="ink"))
            y += len(rows) * rh + 4
    return els

def card_front_elements():
    els = []
    els.append(el_rect(-3, -3, C.CARD_W + 6, C.CARD_H + 6, fill="paper"))
    els.append(el_rect(-3, -3, C.CARD_W + 6, 36, fill="navy"))
    els.append(el_rect(-3, 33, C.CARD_W + 6, 1.4, fill="accent"))
    els.append(el_text(10, 11, C.LABEL, size=10, weight=500, color="cream"))
    els.append(el_text(10, 25, "入驻 30 天行动清单", size=16.5, weight=700, color="paper"))
    els.append(el_text(C.CARD_W - 10, 11, "首月指引卡 · 正面", size=7.5, weight=400, color="cream", align="r"))
    y0 = 42
    rh = 15.2
    for i, act in enumerate(C.CARD_ACTIONS):
        yy = y0 + i * rh
        els.append(el_cbox(10, yy, 5.2))
        els.append(el_text(20, yy + 1.1, f"{i + 1}. {act}", size=11, weight=500, color="ink"))
        if i < len(C.CARD_ACTIONS) - 1:
            els.append(el_line(10, yy + rh - 4.2, C.CARD_W - 10, yy + rh - 4.2, color="cream_t50", sw=0.5))
    els.append(el_rect(-3, C.CARD_H - 8, C.CARD_W + 6, 11, fill="cream_t50"))
    els.append(el_text(10, C.CARD_H - 3.6, "完成一项勾一项 · 全部完成后向管家领取入驻纪念徽章", size=8, weight=400, color="navy"))
    return els

def card_back_elements():
    els = []
    els.append(el_rect(-3, -3, C.CARD_W + 6, C.CARD_H + 6, fill="paper"))
    els.append(el_rect(-3, -3, C.CARD_W + 6, 17, fill="navy"))
    els.append(el_text(10, 8.6, C.LABEL + " · 会员端", size=9.5, weight=500, color="paper"))
    els.append(el_text(C.CARD_W - 10, 8.6, "背面", size=7.5, weight=400, color="cream", align="r"))
    # 二维码占位
    els.append(el_qr((C.CARD_W - 40) / 2, 22, 40))
    els.append(el_text(C.CARD_W / 2, 65.5, C.QR_NOTE, size=8.5, weight=500, color="accent", align="c"))
    els.append(el_line(14, 72, C.CARD_W - 14, 72, color="navy_t25", sw=0.4))
    els.append(el_text(C.CARD_W / 2, 80, "使用三步", size=11, weight=700, color="navy", align="c"))
    y0 = 88
    rh = 13
    for i, st in enumerate(C.CARD_STEPS):
        yy = y0 + i * rh
        els.append({"t": "stepdot", "x": 16, "y": yy, "n": i + 1})
        els.append(el_text(27, yy + 1.4, st, size=10.5, weight=400, color="ink"))
    els.append(el_rect(-3, C.CARD_H - 12, C.CARD_W + 6, 15, fill="cream_t50"))
    els.append(el_text(10, C.CARD_H - 6.8, "入驻 30 天行动清单见卡片正面", size=8, weight=400, color="navy"))
    return els

# ---------------------------------------------------------------- SVG emitter
def color_fill_svg(e):
    if e.get("tint"):
        k = e["tint"]
        return visual_hex(e["fill"], k[1] if isinstance(k, tuple) else k)
    if e.get("fill"):
        key = e["fill"]
        if key in C.TINTS:
            return C.TINTS[key][2]
        return C.PALETTE[key]["hex"]
    return "none"

def emit_svg(elements, w, h, path):
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" '
             f'viewBox="-4 -4 {w + 8} {h + 8}" font-family="{C.FONT_FAMILY}">']
    for e in elements:
        t = e["t"]
        if t == "rect":
            fill, stroke, sw = color_fill_svg(e), (C.PALETTE[e["stroke"]]["hex"] if e.get("stroke") else "none"), e["sw"]
            dash = f' stroke-dasharray="{e["dash"]}"' if e.get("dash") else ""
            parts.append(f'<rect x="{e["x"]}" y="{e["y"]}" width="{e["w"]}" height="{e["h"]}" rx="{e["r"]}" '
                         f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash}/>')
        elif t == "line":
            dash = f' stroke-dasharray="{e["dash"]}"' if e.get("dash") else ""
            lkey = e["color"]
            lhex = C.PALETTE[lkey]["hex"] if lkey in C.PALETTE else visual_hex(*C.TINTS[lkey])
            parts.append(f'<line x1="{e["x1"]}" y1="{e["y1"]}" x2="{e["x2"]}" y2="{e["y2"]}" '
                         f'stroke="{lhex}" stroke-width="{e["sw"]}"{dash}/>')
        elif t == "text":
            ckey = e["color"]
            if ckey in C.PALETTE:
                fill = C.PALETTE[ckey]["hex"]
            elif ckey in C.TINTS:
                fill = visual_hex(*C.TINTS[ckey])
            else:
                fill = ckey
            anchor = {"l": "start", "c": "middle", "r": "end"}[e["align"]]
            by = baseline_y(e["y"], e["size"])
            parts.append(f'<text x="{e["x"]}" y="{by}" font-size="{e["size"] * C.PT:.3f}" font-weight="{e["weight"]}" '
                         f'fill="{fill}" text-anchor="{anchor}">{html.escape(e["s"])}</text>')
        elif t == "cbox":
            parts.append(f'<rect x="{e["x"]}" y="{e["y"]}" width="{e["s"]}" height="{e["s"]}" rx="1" fill="none" '
                         f'stroke="{C.PALETTE["navy"]["hex"]}" stroke-width="0.5"/>')
        elif t == "qr":
            x, y, s = e["x"], e["y"], e["s"]
            t25 = visual_hex(*C.TINTS["navy_t25"])
            parts.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="none" stroke="{C.PALETTE["navy"]["hex"]}" '
                         f'stroke-width="0.6" stroke-dasharray="3,2"/>')
            for cx, cy in ((x + 2, y + 2), (x + s - 10, y + 2), (x + 2, y + s - 10)):
                parts.append(f'<rect x="{cx}" y="{cy}" width="8" height="8" fill="none" stroke="{t25}" stroke-width="0.5"/>')
            parts.append(f'<text x="{x + s / 2}" y="{y + s / 2 + 2}" font-size="9" font-weight="500" fill="{t25}" '
                         f'text-anchor="middle">二维码占位</text>')
        elif t == "stepdot":
            parts.append(f'<circle cx="{e["x"]}" cy="{e["y"] + 2.2}" r="3.4" fill="{C.PALETTE["accent"]["hex"]}"/>')
            parts.append(f'<text x="{e["x"]}" y="{e["y"] + 3.6}" font-size="7" font-weight="700" fill="#FFFFFF" text-anchor="middle">{e["n"]}</text>')
    parts.append("</svg>")
    Path(path).write_text("\n".join(parts), encoding="utf-8")

# ---------------------------------------------------------------- reportlab emitter
FONTS = {}

def register_fonts(c=None):
    from reportlab import rl_config
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    for w, rel in C.FONT_FILES.items():
        name = f"NotoSC{w}"
        if name not in FONTS:
            pdfmetrics.registerFont(TTFont(name, str(ROOT / rel)))
            FONTS[name] = True
    rl_config.canvas_basefontname = "NotoSC400"  # 避免未嵌入的 Helvetica 进资源表
    return FONTS

def rl_color(e, mode):
    """mode='cmyk' → CMYKColor；mode='rgb' → RGB Color。统一解析 key+tint。"""
    if e.get("tint") is not None:
        key = e.get("fill") or e.get("stroke") or e.get("color")
        k = e["tint"][1] if isinstance(e["tint"], tuple) else e["tint"]
    else:
        key = e.get("fill") or e.get("stroke") or e.get("color")
        if key in C.TINTS:
            key, k = C.TINTS[key][0], C.TINTS[key][1]
        else:
            k = 1.0
    if key == "paper" and k == 1.0:
        return Color(1, 1, 1) if mode == "rgb" else CMYKColor(0, 0, 0, 0)
    c, m, y, kk = tint_cmyk(key, k)
    if mode == "rgb":
        r = 255 - round(255 * min(1, c * 0.9 + kk))
        g = 255 - round(255 * min(1, m * 0.8 + kk))
        b = 255 - round(255 * min(1, y * 0.9 + kk))
        return Color(r / 255, g / 255, b / 255)
    return CMYKColor(c, m, y, kk)

def _shift_elements(elements, off):
    """布局坐标系以 TrimBox 原点为基准；加出血时整体平移 off（元素本就允许 -3..W+3 出血延伸）。"""
    out = []
    for e in elements:
        e = dict(e)
        t = e["t"]
        if t == "rect":
            e["x"] += off; e["y"] += off
        elif t == "line":
            e["x1"] += off; e["y1"] += off; e["x2"] += off; e["y2"] += off
        elif t in ("text", "cbox", "qr", "stepdot"):
            e["x"] += off; e["y"] += off
        out.append(e)
    return out

def emit_pdf(elements, w_mm, h_mm, path, mode="cmyk", register=True, bleed_mm=0.0):
    """bleed_mm>0 时页面 = trim + 四边 bleed，元素整体平移进出血；TrimBox 由 postprocess 回设为中央 trim 区。"""
    if bleed_mm:
        elements = _shift_elements(elements, bleed_mm)
        w_mm += 2 * bleed_mm
        h_mm += 2 * bleed_mm
    if register:
        register_fonts()
    c = rl_canvas.Canvas(str(path), pagesize=(w_mm * MMPT, h_mm * MMPT),
                         pageCompression=1)
    for e in elements:
        t = e["t"]
        if t == "rect":
            c.saveState()
            col = rl_color(e, mode)
            if e.get("fill"):
                c.setFillColor(col); c._do_fill = 1
            if e.get("stroke"):
                c.setStrokeColor(rl_color({**e, "fill": None, "tint": None, "stroke": e["stroke"]}, mode))
                c.setLineWidth(e["sw"] * MMPT)
                if e.get("dash"):
                    c.setDash([v * MMPT for v in e["dash"]], 0)
            if e.get("fill") and e.get("stroke"):
                c.roundRect(e["x"] * MMPT, (h_mm - e["y"] - e["h"]) * MMPT, e["w"] * MMPT, e["h"] * MMPT, e["r"] * MMPT, stroke=1, fill=1)
            elif e.get("fill"):
                c.roundRect(e["x"] * MMPT, (h_mm - e["y"] - e["h"]) * MMPT, e["w"] * MMPT, e["h"] * MMPT, e["r"] * MMPT, stroke=0, fill=1)
            elif e.get("stroke"):
                c.roundRect(e["x"] * MMPT, (h_mm - e["y"] - e["h"]) * MMPT, e["w"] * MMPT, e["h"] * MMPT, e["r"] * MMPT, stroke=1, fill=0)
            c.restoreState()
        elif t == "line":
            c.saveState()
            c.setStrokeColor(rl_color({"color": e["color"]}, mode)); c.setLineWidth(e["sw"] * MMPT)
            if e.get("dash"):
                c.setDash([v * MMPT for v in e["dash"]], 0)
            p = c.beginPath()
            p.moveTo(e["x1"] * MMPT, (h_mm - e["y1"]) * MMPT); p.lineTo(e["x2"] * MMPT, (h_mm - e["y2"]) * MMPT)
            c.drawPath(p, stroke=1, fill=0)
            c.restoreState()
        elif t == "text":
            key = e["color"]
            if key in C.PALETTE:
                col_e = {"color": key}
            elif key in C.TINTS:
                col_e = {"color": C.TINTS[key][0], "tint": C.TINTS[key][1]}
            else:
                col_e = {"color": "navy"}
            c.setFillColor(rl_color(col_e, mode))
            c.setFont(f"NotoSC{e['weight']}", e["size"])
            s = e["s"]
            size = e["size"]
            if e["align"] == "l":
                c.drawString(e["x"] * MMPT, (h_mm - baseline_y(e["y"], size)) * MMPT, s)
            elif e["align"] == "c":
                c.drawCentredString(e["x"] * MMPT, (h_mm - baseline_y(e["y"], size)) * MMPT, s)
            else:
                c.drawRightString(e["x"] * MMPT, (h_mm - baseline_y(e["y"], size)) * MMPT, s)
        elif t == "cbox":
            c.saveState()
            c.setStrokeColor(rl_color({"color": "navy"}, mode)); c.setLineWidth(0.5 * MMPT)
            c.roundRect(e["x"] * MMPT, (h_mm - e["y"] - e["s"]) * MMPT, e["s"] * MMPT, e["s"] * MMPT, 1 * MMPT, stroke=1, fill=0)
            c.restoreState()
        elif t == "qr":
            x, y, s = e["x"], e["y"], e["s"]
            c.saveState()
            c.setStrokeColor(rl_color({"color": "navy"}, mode)); c.setLineWidth(0.6 * MMPT)
            c.setDash([3 * MMPT, 2 * MMPT], 0)
            c.rect(x * MMPT, (h_mm - y - s) * MMPT, s * MMPT, s * MMPT, stroke=1, fill=0)
            c.setDash([], 0)
            c.setStrokeColor(rl_color({"color": "navy", "tint": 0.25}, mode)); c.setLineWidth(0.5 * MMPT)
            for cx, cy in ((x + 2, y + 2), (x + s - 10, y + 2), (x + 2, y + s - 10)):
                c.rect(cx * MMPT, (h_mm - cy - 8) * MMPT, 8 * MMPT, 8 * MMPT, stroke=1, fill=0)
            c.setFillColor(rl_color({"color": "navy", "tint": 0.25}, mode))
            c.setFont("NotoSC500", 9)
            c.drawCentredString((x + s / 2) * MMPT, (h_mm - baseline_y(y + s / 2 - 2, 9)) * MMPT, "二维码占位")
            c.restoreState()
        elif t == "stepdot":
            c.saveState()
            c.setFillColor(rl_color({"color": "accent"}, mode))
            c.circle(e["x"] * MMPT, (h_mm - e["y"] - 2.2) * MMPT, 3.4 * MMPT, stroke=0, fill=1)
            c.setFillColor(Color(1, 1, 1) if mode == "rgb" else CMYKColor(0, 0, 0, 0))
            c.setFont("NotoSC700", 7)
            c.drawCentredString(e["x"] * MMPT, (h_mm - baseline_y(e["y"] - 1.4, 7)) * MMPT, str(e["n"]))
            c.restoreState()
    c.showPage()
    c.save()

# ---------------------------------------------------------------- build
def main():
    svg = ROOT / "assets" / "svg"
    prn = ROOT / "assets" / "print"
    scr = ROOT / "assets" / "screen"
    pre = ROOT / "assets" / "prepress"
    for p in (svg, prn, scr, pre):
        p.mkdir(parents=True, exist_ok=True)

    # --- SVG 母版（可编辑矢量源）
    emit_svg(letter_elements(template=True), C.LETTER_W, C.LETTER_H, svg / "letter_template.svg")
    emit_svg(letter_elements(template=False), C.LETTER_W, C.LETTER_H, svg / "letter_sample_filled.svg")
    for p in range(1, C.BOOK_PAGES + 1):
        emit_svg(handbook_page_elements(p), C.BOOK_W, C.BOOK_H, svg / f"handbook_p{p:02d}.svg")
    emit_svg(card_front_elements(), C.CARD_W, C.CARD_H, svg / "card_front.svg")
    emit_svg(card_back_elements(), C.CARD_W, C.CARD_H, svg / "card_back.svg")

    # --- 印刷 PDF（DeviceCMYK，页面=裁切+3mm 出血）
    jobs = [
        ("letter_print.pdf", letter_elements(True), C.LETTER_W, C.LETTER_H),
        ("handbook_print.pdf", None, C.BOOK_W, C.BOOK_H),
        ("card_print.pdf", None, C.CARD_W, C.CARD_H),
    ]
    emit_pdf(letter_elements(True), C.LETTER_W, C.LETTER_H, prn / "letter_print.pdf", "cmyk", bleed_mm=3)
    # 手册 16 页
    import pymupdf
    tmp_pages = []
    for p in range(1, C.BOOK_PAGES + 1):
        f = prn / f"_hb_{p:02d}.pdf"
        emit_pdf(handbook_page_elements(p), C.BOOK_W, C.BOOK_H, f, "cmyk", bleed_mm=3)
        tmp_pages.append(f)
    merge_pdf(tmp_pages, prn / "handbook_print.pdf")
    for f in tmp_pages:
        f.unlink()
    tmp2 = []
    f1 = prn / "_card_f.pdf"; f2 = prn / "_card_b.pdf"
    emit_pdf(card_front_elements(), C.CARD_W, C.CARD_H, f1, "cmyk", bleed_mm=3)
    emit_pdf(card_back_elements(), C.CARD_W, C.CARD_H, f2, "cmyk", bleed_mm=3)
    merge_pdf([f1, f2], prn / "card_print.pdf")
    f1.unlink(); f2.unlink()

    # --- 屏幕 PDF（sRGB，裁切尺寸，无出血）
    emit_pdf(letter_elements(False), C.LETTER_W, C.LETTER_H, scr / "letter_screen.pdf", "rgb")
    for p in range(1, C.BOOK_PAGES + 1):
        f = scr / f"_hb_{p:02d}.pdf"
        emit_pdf(handbook_page_elements(p), C.BOOK_W, C.BOOK_H, f, "rgb")
        tmp2.append(f)
    merge_pdf(tmp2, scr / "handbook_screen.pdf")
    for f in tmp2:
        f.unlink()
    g1 = scr / "_card_f.pdf"; g2 = scr / "_card_b.pdf"
    emit_pdf(card_front_elements(), C.CARD_W, C.CARD_H, g1, "rgb")
    emit_pdf(card_back_elements(), C.CARD_W, C.CARD_H, g2, "rgb")
    merge_pdf([g1, g2], scr / "card_screen.pdf")
    g1.unlink(); g2.unlink()

    # --- PDF 后处理：TrimBox/BleedBox + CMYK OutputIntent
    trims = {"letter_print.pdf": (C.LETTER_W, C.LETTER_H), "handbook_print.pdf": (C.BOOK_W, C.BOOK_H),
             "card_print.pdf": (C.CARD_W, C.CARD_H)}
    for name, (tw, th) in trims.items():
        postprocess(prn / name, tw, th)

    # --- 印前截图：300dpi 渲染（PIL 写入 dpi 元数据）
    dpi = 300
    from PIL import Image as PILImage
    for name in trims:
        doc = pymupdf.open(prn / name)
        for i, page in enumerate(doc):
            pix = page.get_pixmap(matrix=pymupdf.Matrix(dpi / 72, dpi / 72))
            out = pre / f"{name.replace('_print.pdf', '')}_p{i + 1:02d}_300dpi.png"
            img = PILImage.frombytes("RGB", (pix.width, pix.height), pix.samples)
            img.save(str(out), dpi=(dpi, dpi))
        doc.close()
    print("BUILD OK")

def merge_pdf(files, out):
    import pymupdf
    doc = pymupdf.open()
    for f in files:
        src = pymupdf.open(f)
        doc.insert_pdf(src)
        src.close()
    doc.save(str(out), garbage=4, deflate=True)
    doc.close()

def postprocess(path, trim_w, trim_h):
    """设置 TrimBox/BleedBox + SWOP CMYK OutputIntent（印刷 PDF）。"""
    import pymupdf
    doc = pymupdf.open(path)
    mm = MMPT
    bleed = 3 * mm
    for page in doc:
        w, h = page.rect.width, page.rect.height
        # PDF 坐标系原点左下；对称留白可直接用
        doc.xref_set_key(page.xref, "TrimBox", f"[{bleed:.2f} {bleed:.2f} {w - bleed:.2f} {h - bleed:.2f}]")
        doc.xref_set_key(page.xref, "BleedBox", f"[0 0 {w:.2f} {h:.2f}]")
    icc = Path("C:/Windows/System32/spool/drivers/color/RSWOP.icm").read_bytes()
    x = doc.get_new_xref()
    doc.update_object(x, "<< /N 4 >>")
    doc.update_stream(x, icc)
    intent = (f"<< /Type /OutputIntent /S /GTS_PDFX /OutputConditionIdentifier (US Web Coated SWOP) "
              f"/Info (US Web Coated SWOP CMYK) /RegistryName (http://www.color.org) /DestOutputProfile {x} 0 R >>")
    doc.xref_set_key(doc.pdf_catalog(), "OutputIntents", f"[{intent}]")
    doc.saveIncr()
    doc.close()

if __name__ == "__main__":
    main()
