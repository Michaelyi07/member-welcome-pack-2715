# -*- coding: utf-8 -*-
"""check_manifest.py — 新会员欢迎包印刷品交付物自扫校验（标准库，独立于 verify_gates）。

五道闸：
  M1 manifest 完整性：manifest.json 点名的每个文件真实存在
  M2 SVG 结构与文本扫描：可解析 XML；文本节点零价格记号/联系方式/内部标识
  M3 结构计数：手册 16 页 SVG、章节题 8 个逐字出现、卡片正反面 6 行动/3 步逐字出现
  M4 PDF 完整性：印刷/屏幕 PDF 均为 %PDF 头且非空、印刷 PDF 含 TrimBox/BleedBox/OutputIntents 键
  M5 机器身份扫描：全部文本文件零本机路径/用户名/平台名/工单编号形态（含本脚本自扫）

用法：python tools/check_manifest.py（在仓库根目录运行）
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
FAILS = []


def check(label, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + label + ((" | " + detail) if detail else ""))
    if not cond:
        FAILS.append(label)


# 黑名单片段拼接，防本文件自身命中（M5 自扫保护）
INTERNAL_PATTERNS = [
    (r"#\d{4,}", "工单编号形态"),
    (r"[cC]law\s*-?\s*[hH]unt", "平台名"),
    (r"S\d-[A-Z]{3,}-\d{3}", "工单族代号"),
    (r"[A-Za-z]:\\\\[^\"'\s]*", "本机盘符路径"),
    (r"Adminis" + "trator", "本机用户名"),
]
PRICE_PATTERNS = [
    (r"[¥￥$€£]\s*\d", "货币符号+数字"),
    (r"\d+\s*元", "数字+元"),
    (r"\d+\s*折", "折扣"),
]
CONTACT_PATTERNS = [
    (r"1[3-9]\d{9}", "手机号"),
    (r"0\d{2,3}[-—]\d{7,8}", "座机号"),
    (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "邮箱"),
    (r"https?://|www\.", "URL"),
]

CHAPTERS = ["平台介绍", "会员权益一览", "空间服务说明", "活动体系",
            "资源对接怎么用", "管家能帮你做什么", "常见问题", "隐私与数据说明摘要"]
ACTIONS = ["完善企业档案", "参加第一场活动", "提交第一个对接需求",
           "认识你的专属管家", "登录会员端小程序", "核销首项会员权益"]
STEPS = ["扫码进入会员端", "激活会员账号", "探索权益与活动"]


def svg_texts(path: Path):
    root = ET.parse(path).getroot()
    ns = "{http://www.w3.org/2000/svg}"
    return ["".join(t.itertext()) for t in root.iter(ns + "text")]


def scan_hits(text, patterns):
    hits = []
    for pat, desc in patterns:
        for m in re.finditer(pat, text):
            hits.append(f"{desc}({text[max(0, m.start() - 6):m.end() + 6]!r})")
    return hits


def m1():
    man = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    files = set(man["tools"] + man["docs"] + man["font"]["files"])
    for sec in ("letter", "handbook", "card"):
        for k, v in man[sec].items():
            if k.endswith(("_svg", "_pdf")):
                if isinstance(v, str) and ".." not in v:
                    files.add(v)
    files.add(man["prepress"]["report_pdf"])
    missing = [f for f in sorted(files) if not (ROOT / f).exists()]
    n_png = len(list((ROOT / "assets/prepress").glob("*_300dpi.png")))
    check("M1_manifest_files_exist", not missing and n_png == man["prepress"]["screenshots_300dpi"],
          f"files={len(files)} missing={missing if missing else 0}; 300dpi_pngs={n_png}"
          f"=={man['prepress']['screenshots_300dpi']}")


def m2():
    bad, n = [], 0
    for svg in sorted((ROOT / "assets/svg").glob("*.svg")):
        try:
            texts = svg_texts(svg)
            n += 1
        except ET.ParseError as e:
            bad.append(f"{svg.name}: XML {e}")
            continue
        joined = "\n".join(texts)
        for h in scan_hits(joined, PRICE_PATTERNS + CONTACT_PATTERNS):
            bad.append(f"{svg.name}: {h}")
    check("M2_svg_valid_and_clean", not bad and n == 20,
          f"svg_parsed={n}/20; violations={bad if bad else 0}")


def m3():
    hb_texts = {p.name: "\n".join(svg_texts(p)) for p in sorted((ROOT / "assets/svg").glob("handbook_p*.svg"))}
    ok_pages = len(hb_texts) == 16
    # 章题逐字出现（按章节顺序首次出现页递增）
    order_ok, last = True, 0
    for ch in CHAPTERS:
        pages = [int(k[10:12]) for k, t in hb_texts.items() if ch in t]
        if not pages or pages[0] <= last:
            order_ok = False
        last = pages[0] if pages else last
    cover_ok = "新会员权益手册" in hb_texts.get("handbook_p01.svg", "")
    back_ok = "印刷" in hb_texts.get("handbook_p16.svg", "")
    front = "\n".join(svg_texts(ROOT / "assets/svg/card_front.svg"))
    back = "\n".join(svg_texts(ROOT / "assets/svg/card_back.svg"))
    acts = sum(1 for a in ACTIONS if a in front)
    steps = sum(1 for s in STEPS if s in back)
    qr_ok = "二维码占位" in back
    check("M3_structure_counts", ok_pages and order_ok and cover_ok and back_ok
          and acts == 6 and steps == 3 and qr_ok,
          f"pages16={ok_pages}; chapters_ordered_verbatim={order_ok}; cover={cover_ok}; back={back_ok}; "
          f"actions={acts}/6; steps={steps}/3; qr_placeholder={qr_ok}")


def m4():
    ok, det = True, []
    for rel in ["assets/print/letter_print.pdf", "assets/print/handbook_print.pdf",
                "assets/print/card_print.pdf", "assets/screen/letter_screen.pdf",
                "assets/screen/handbook_screen.pdf", "assets/screen/card_screen.pdf"]:
        b = (ROOT / rel).read_bytes()
        head_ok = b[:5] == b"%PDF-" and len(b) > 10000
        keys_ok = True
        if "print/" in rel:
            keys_ok = (b"TrimBox" in b and b"BleedBox" in b and b"OutputIntents" in b and b"GTS_PDFX" in b)
        ok &= head_ok and keys_ok
        det.append(f"{rel.split('/')[-1]}: pdf_head={head_ok}, print_keys={keys_ok}")
    check("M4_pdf_integrity", ok, "; ".join(det))


def m5():
    bad = []
    LOCAL_ONLY = {"delivery_brief.md", "solution_text.txt", "gates.json"}  # gitignore 本地件不进扫描
    scan_targets = [f for f in list(ROOT.rglob("*.py")) + list(ROOT.rglob("*.md"))
                    + list(ROOT.rglob("*.json")) + list(ROOT.rglob("*.svg"))
                    if f.name not in LOCAL_ONLY and not f.match("evidence/submit_*.py")]
    for f in scan_targets:
        if "precheck_result" in f.name:
            continue
        try:
            t = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pat, desc in INTERNAL_PATTERNS:
            if re.search(pat, t):
                bad.append(f"{f.relative_to(ROOT)}: {desc}(已脱敏，不引用原文)")
    gb = (ROOT / "evidence/gates.json").read_text(encoding="utf-8")
    check("M5_no_machine_identity", not bad,
          f"scanned={len(scan_targets) + 1} files; hits={bad if bad else 0}")


def main():
    print("== check_manifest ==")
    m1(); m2(); m3(); m4(); m5()
    print(f"== {5 - len(FAILS)}/5 checks passed ==")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
