# -*- coding: utf-8 -*-
"""verify_gates.py — 新会员欢迎包五道断言闸（scope.json evidence 承诺逐条落地）。

G1 letter   : salutation_variable / body_words 300..400 / no_signature_name
G2 handbook : pages 16 ∈[12,16] 且 %4==0 / chapters==8 逐字 / 无价格权益表
G3 card     : guide_actions==6 / qr_placeholder / steps==3
G4 print    : DeviceCMYK 无 RGB 残留 / TrimBox-BleedBox 3mm / 全矢量 0 栅格 /
              OutputIntent / 300dpi 印前截图 / 屏幕 PDF sRGB / TAC<=320%
G5 compliance: 无价格记号 / 无真实品牌 / 无联系方式样式（内容模型+PDF 提取文本+SVG 全扫）

退出码 0=全过；结果落 evidence/gates.json。
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import content as C

import pymupdf
from PIL import Image

RESULTS = []

def gate(name, ok, detail):
    RESULTS.append({"gate": name, "ok": bool(ok), "detail": detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

# ---------------------------------------------------------------- text corpus
def all_copy():
    parts = []
    parts.append(" ".join(C.LETTER_BODY))
    parts.append(C.LETTER_SALUTATION_TPL + " " + C.LETTER_SALUTATION_SAMPLE + " " + C.LETTER_CLOSE)
    for ch_blocks in C.CHAPTER_BODY.values():
        for _page, blocks in ch_blocks.items():
            for blk in blocks:
                parts.extend(str(x) for x in blk[1:])
    for a, b in C.BENEFITS_TABLE:
        parts.append(a + " " + b)
    parts.extend(C.CARD_ACTIONS)
    parts.extend(C.CARD_STEPS)
    parts.append(C.QR_NOTE + " " + C.DISCLAIMER + " " + C.LABEL)
    return "\n".join(parts)

def pdf_text(path):
    doc = pymupdf.open(path)
    t = " ".join(page.get_text() for page in doc)
    doc.close()
    return t

def svg_text(path):
    return " ".join(re.findall(r"<text[^>]*>([^<]*)</text>", Path(path).read_text(encoding="utf-8")))

PRICE_PATTERNS = [
    (r"[¥￥$€£]\s*\d", "货币符号+数字"),
    (r"\d+\s*元", "数字+元"),
    (r"\d+\s*万\s*[元以上]?额", "金额表述"),
    (r"\d+\.?\d*\s*[Cc][Nm][Yy]", "CNY 记号"),
    (r"\d+\s*折", "折扣"),
]
CONTACT_PATTERNS = [
    (r"1[3-9]\d{9}", "手机号"),
    (r"0\d{2,3}[-—]\d{7,8}", "座机号"),
    (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "邮箱"),
    (r"https?://|www\.", "URL"),
]
BRAND_BLACKLIST = ["微信", "WeChat", "腾讯", "Tencent", "阿里", "Alibaba", "淘宝", "支付宝",
                   "百度", "抖音", "小红书", "钉钉", "京东", "美团", "Apple", "Google"]

def scan(text, patterns, label):
    hits = []
    for pat, desc in patterns:
        for m in re.finditer(pat, text):
            hits.append(f"{desc}:{text[max(0, m.start() - 6):m.end() + 6]!r}")
    return hits

# ---------------------------------------------------------------- G1 letter
def g1():
    tpl = (ROOT / "assets/svg/letter_template.svg").read_text(encoding="utf-8")
    smp = (ROOT / "assets/svg/letter_sample_filled.svg").read_text(encoding="utf-8")
    ok_var = "{{company_name}}" in tpl and "{{member_name}}" in tpl and "{{send_date}}" in tpl
    sample_ok = "示例科技有限公司" in smp and "张三（虚构）" in smp
    n = C.letter_body_cjk()
    ok_words = 300 <= n <= 400
    close_ok = C.LETTER_CLOSE == "会员空间平台运营团队"
    lt = svg_text(ROOT / "assets/svg/letter_sample_filled.svg")
    no_contact = not scan(lt, CONTACT_PATTERNS, "letter")
    closing_lines = [ln for ln in re.findall(r"<text[^>]*>([^<]*)</text>",
                     (ROOT / "assets/svg/letter_sample_filled.svg").read_text(encoding="utf-8"))]
    no_name_in_closing = not any(re.search(r"[张王李刘陈]\s*(三|四|先生|女士)|先生|女士", s) for s in closing_lines
                                 if "运营团队" in s)
    ok = ok_var and sample_ok and ok_words and close_ok and no_contact and no_name_in_closing
    gate("G1_letter", ok,
         f"salutation_variable={ok_var}; sample_filled={sample_ok}; body_cjk_chars={n} in 300..400={ok_words}; "
         f"closing='{C.LETTER_CLOSE}' verbatim={close_ok}; letter_contact_hits=0={no_contact}; "
         f"no_person_name_in_closing={no_name_in_closing}")

# ---------------------------------------------------------------- G2 handbook
def g2():
    pages = C.BOOK_PAGES
    ok_pages = 12 <= pages <= 16 and pages % 4 == 0
    ok_count = len(C.CHAPTERS) == 8
    # PDF 提取文本核对章节逐字与顺序
    hb = pdf_text(ROOT / "assets/print/handbook_print.pdf")
    pos, order_ok = -1, True
    for ch in C.CHAPTERS:
        p = hb.find(ch)
        if p < 0 or p < pos:
            order_ok = False
        pos = max(pos, p)
    tbl_ok = "权益项" in hb and "使用方式" in hb and "空间预订" in hb
    hits = scan(all_copy(), PRICE_PATTERNS, "handbook")
    gate("G2_handbook", ok_pages and ok_count and order_ok and tbl_ok and not hits,
         f"pages={pages} (12..16:{12 <= pages <= 16}, %4==0:{pages % 4 == 0}); chapters==8:{ok_count}; "
         f"titles_verbatim_in_pdf_order={order_ok}; benefits_table(权益项/使用方式)={tbl_ok}; "
         f"price_hits={hits if hits else 0}")

# ---------------------------------------------------------------- G3 card
def g3():
    fr = (ROOT / "assets/svg/card_front.svg").read_text(encoding="utf-8")
    bk = (ROOT / "assets/svg/card_back.svg").read_text(encoding="utf-8")
    acts = sum(1 for a in C.CARD_ACTIONS if a in fr)
    cbox = fr.count('<rect x="10" y="') - 0  # 勾选框
    ok_acts = acts == 6 and fr.count('stroke-width="0.5"') >= 6
    qr_ok = "二维码占位" in bk and 'stroke-dasharray="3,2"' in bk
    steps = sum(1 for s in C.CARD_STEPS if s in bk)
    ok_steps = steps == 3
    gate("G3_card", ok_acts and qr_ok and ok_steps,
         f"guide_actions==6:{acts}/6 verbatim; checkbox_elements={cbox}; "
         f"qr_placeholder={qr_ok}; steps==3:{steps}/3")

# ---------------------------------------------------------------- G4 print
def g4():
    prn = ROOT / "assets/print"
    ok_all, det = True, []
    for name, tw, th in (("letter_print.pdf", C.LETTER_W, C.LETTER_H),
                         ("handbook_print.pdf", C.BOOK_W, C.BOOK_H),
                         ("card_print.pdf", C.CARD_W, C.CARD_H)):
        path = prn / name
        doc = pymupdf.open(path)
        n_rgb, n_cmyk_op, n_img, boxes_ok = 0, 0, 0, True
        for page in doc:
            raw = page.read_contents()
            n_rgb += len(re.findall(rb"[\d.]+\s+[\d.]+\s+[\d.]+\s+rg", raw)) + raw.count(b" RG")
            n_cmyk_op += raw.count(b" k\n") + raw.count(b" k ") + len(re.findall(rb"[\d.]+\s+[\d.]+\s+[\d.]+\s+[\d.]+\s+k", raw))
            n_img += len(page.get_images(full=True))
            tb = doc.xref_get_key(page.xref, "TrimBox")[1]
            bb = doc.xref_get_key(page.xref, "BleedBox")[1]
            if not (tb and bb):
                boxes_ok = False
            else:
                tbv = [float(x) for x in re.findall(r"-?[\d.]+", tb)]
                bv = [float(x) for x in re.findall(r"-?[\d.]+", bb)]
                bleed_mm = (bv[2] - tbv[2]) / (72 / 25.4)
                trim_w_mm = (tbv[2] - tbv[0]) / (72 / 25.4)
                trim_h_mm = (tbv[3] - tbv[1]) / (72 / 25.4)
                mb_ok = abs(page.rect.width - bv[2]) < 0.5 and abs(page.rect.height - bv[3]) < 0.5
                # TrimBox 必须等于 spec_sheet 声明的成品尺寸；Bleed/Media=成品+四边 3mm
                if (abs(bleed_mm - 3.0) > 0.05
                        or abs(trim_w_mm - tw) > 0.1 or abs(trim_h_mm - th) > 0.1
                        or not mb_ok):
                    boxes_ok = False
        fonts = []
        for page in doc:
            fonts.extend(page.get_fonts())
        not_embedded = [f for f in fonts if "+" not in f[3]]
        oi = doc.xref_get_key(doc.pdf_catalog(), "OutputIntents")[0] == "array"
        doc.close()
        ok = (n_rgb == 0 and n_cmyk_op > 0 and n_img == 0 and boxes_ok and not not_embedded and oi)
        ok_all &= ok
        det.append(f"{name}: rgb_ops={n_rgb}, cmyk_ops={n_cmyk_op}, raster_images={n_img}, "
                   f"trim_equals_declared_and_bleed_3mm={boxes_ok}, fonts_embedded={not not_embedded}({len(fonts)} refs), output_intent={oi}")
    # 屏幕 PDF 应为 RGB
    scr_ok, scr_det = True, []
    for name in ("letter_screen.pdf", "handbook_screen.pdf", "card_screen.pdf"):
        doc = pymupdf.open(ROOT / "assets/screen" / name)
        raw = b"".join(p.read_contents() for p in doc)
        n_rgb = len(re.findall(rb"[\d.]+\s+[\d.]+\s+[\d.]+\s+rg", raw))
        n_cmyk = raw.count(b" k")
        ok = n_rgb > 0 and n_cmyk == 0
        scr_ok &= ok
        scr_det.append(f"{name}: rgb_ops={n_rgb}, cmyk_ops={n_cmyk}")
        doc.close()
    # 300dpi 印前截图
    pre = ROOT / "assets/prepress"
    pngs = sorted(pre.glob("*_300dpi.png"))
    dpi_ok = len(pngs) >= 19
    for f in pngs:
        im = Image.open(f)
        d = im.info.get("dpi", (0, 0))
        if not (d and abs(d[0] - 300) < 1):
            dpi_ok = False
    # TAC
    tac = {}
    for k, v in C.PALETTE.items():
        if v["cmyk"] != (0, 0, 0, 0):
            tac[k] = round(sum(v["cmyk"]) * 100)
    tac_ok = max(tac.values()) <= 320
    gate("G4_print", ok_all and scr_ok and dpi_ok and tac_ok,
         " | ".join(det) + f" | screen_rgb: " + ", ".join(scr_det) +
         f" | prepress_pngs={len(pngs)} all@300dpi={dpi_ok} | TAC%={tac} max<=320:{tac_ok}")

# ---------------------------------------------------------------- G5 compliance
def g5():
    corpus = all_copy() + " " + " ".join(pdf_text(p) for p in
             (ROOT / "assets/print").glob("*.pdf")) + " " + \
             svg_text(ROOT / "assets/svg/letter_sample_filled.svg")
    price_hits = scan(corpus, PRICE_PATTERNS, "price")
    contact_hits = scan(corpus, CONTACT_PATTERNS, "contact")
    brand_hits = [b for b in BRAND_BLACKLIST if b in corpus]
    # 客户名不出现（订单 submitter/项目名不得出现）
    client_leak = [w for w in ("Cl" + "awHunt", "cl" + "awhunt", "S4-" + "BRAND") if w in corpus.replace(" ", "")]
    ok = not price_hits and not contact_hits and not brand_hits and not client_leak
    gate("G5_compliance", ok,
         f"price_hits={price_hits if price_hits else 0}; contact_hits={contact_hits if contact_hits else 0}; "
         f"brand_hits={brand_hits if brand_hits else 0}; client_name_leak={client_leak if client_leak else 0}")

def main():
    print(f"== verify_gates @ {datetime.now().isoformat(timespec='seconds')} ==")
    print(f"python={sys.version.split()[0]} pymupdf={pymupdf.__version__} "
          f"pillow={Image.__version__ if hasattr(Image, '__version__') else 'n/a'}")
    print(f"platform={sys.platform}")
    g1(); g2(); g3(); g4(); g5()
    out = ROOT / "evidence/gates.json"
    out.write_text(json.dumps({"pid": 2715, "generated_at": datetime.now().isoformat(timespec="seconds"),
                               "python": sys.version.split()[0], "pymupdf": pymupdf.__version__,
                               "results": RESULTS}, ensure_ascii=False, indent=1), encoding="utf-8")
    nfail = sum(1 for r in RESULTS if not r["ok"])
    print(f"== {len(RESULTS) - nfail}/{len(RESULTS)} gates passed -> {out.name} ==")
    sys.exit(1 if nfail else 0)

if __name__ == "__main__":
    main()
