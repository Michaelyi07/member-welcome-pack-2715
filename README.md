# 新会员欢迎包印刷品（欢迎信 · A5 权益手册 · 首月指引卡）

一套面向商务会员空间平台的新会员入驻印刷物料：**A4 欢迎信（称呼合并变量）+ A5 骑马钉 16 页会员权益手册（8 章）+ A6 双面首月指引卡（6 项行动清单 / 二维码占位 + 使用三步）**。全部文案为虚构示例，不含具体价格、真实品牌、人名与联系方式。

说明：仓库 URL 的账户名（Michaelyi07）是平台要求的发布账号标识，不属于交付内容；交付内容中的人名/企业名均为虚构。

## 交付物清单

| 交付物 | 文件 |
|---|---|
| 欢迎信可编辑模板（变量） | `assets/svg/letter_template.svg` |
| 欢迎信填写样例 | `assets/svg/letter_sample_filled.svg` |
| 权益手册 16 页矢量母版 | `assets/svg/handbook_p01.svg` … `handbook_p16.svg` |
| 首月指引卡正/反面母版 | `assets/svg/card_front.svg`、`card_back.svg` |
| 印刷版 PDF（DeviceCMYK / 3mm 出血 / TrimBox+BleedBox） | `assets/print/letter_print.pdf`、`handbook_print.pdf`、`card_print.pdf` |
| 屏幕版 PDF（sRGB / 裁切尺寸） | `assets/screen/letter_screen.pdf`、`handbook_screen.pdf`、`card_screen.pdf` |
| 印前检查截图（300dpi） | `assets/prepress/*_pNN_300dpi.png`（19 张） |
| 印前检查报告（色彩/出血/分辨率/字体/总墨量） | `assets/prepress/prepress_report.pdf` |
| 印刷规格书 | `docs/spec_sheet.md` |
| 逐闸验证记录 | `verification_log.md`、`evidence/gates.json` |
| 中文字体（OFL 1.1 可商用） | `assets/fonts/NotoSansSC-{400,500,700}.ttf`（按交付内容子集化的静态实例，家族名不变；完整字体可自 Google Fonts「Noto Sans SC」获取） |

## 重建与验证（Running）

依赖：Python 3.11+，`reportlab`、`pymupdf`、`pillow`、`fonttools`（建议独立 venv）。

```bash
python tools/build_all.py            # 生成 SVG 母版 + 印刷/屏幕 PDF + 300dpi 截图
python tools/make_prepress_report.py # 生成印前检查报告 PDF
python tools/verify_gates.py         # 五道断言闸 G1–G5（退出码 0=全过）
python tools/check_manifest.py       # 交付物自扫校验（标准库）
```

验证环境（实测）：Windows / Python 3.13.14 / reportlab 5.1.3 / pymupdf 2.2 / pillow 13.0.0。完整命令与原始输出见 `verification_log.md`。

## 验收标准对应（AC 映射）

1. **欢迎信**：称呼为变量（`{{company_name}}`、`{{member_name}}`），正文 334 汉字（300–400 区间，仅计 CJK 汉字），落款「会员空间平台运营团队」，无人名与联系方式 → `verify_gates.py G1`。
2. **手册**：16 页（∈[12,16] 且 %4==0），8 章（章题逐字、顺序经 PDF 提取文本核对），权益表两列（权益项/使用方式）无价格 → `G2`。
3. **指引卡**：正面 6 项可打勾（勾选框+逐字条目），背面二维码占位 + 使用三步 → `G3`。
4. **印刷文件**：DeviceCMYK（rg/RG 记号=0 自动扫描）、四边 3mm 出血（TrimBox↔BleedBox 断言）、全矢量 0 栅格对象、字体全部子集嵌入、300dpi 印前截图（PNG dpi 元数据）、TAC≤320%、另附 sRGB 屏幕 PDF → `G4`。
5. **合规**：价格记号 / 联系方式样式 / 真实品牌名黑名单扫描 = 0 命中 → `G5`。

## 对接点（Integration Points）

| 对接项 | 说明 |
|---|---|
| 卡背二维码占位 | 上线后替换为会员端真实二维码（保留静区） |
| 欢迎信合并变量 | `{{company_name}} / {{member_name}} / {{send_date}}` → 会员数据中台字段 |
| 手册权益细则 | 以会员端公示内容为准（文案中已标注） |

本单无代码后端依赖，不引入任何第三方 SDK；视觉沿用上线物料基础规范：占位文字标「会员空间平台」，主色 #1F2A44、辅色 #E8DCC8、强调色 #E4572E，可商用开源中文黑体（Noto Sans SC，OFL 1.1，字体文件随仓库提供）。

## 口径说明（设计选择显式声明）

- 16 页骑马钉的偶数开篇位共 7 个（p2–p14），第 1–7 章均在偶数页开篇，第 8 章「隐私与数据说明摘要」落于 p15（16P 算术下唯一可行位置）。
- 印刷 PDF 为 16 页顺序数字母版（每页含 TrimBox/BleedBox）；骑马钉拼版由印厂 RIP 按标准执行，8 张印张（2-up 双面）的页序映射表见 docs/spec_sheet.md「拼版说明」。
- 印刷 PDF 为全矢量 DeviceCMYK 输出，内嵌 GTS_PDFX 输出意图（US Web Coated SWOP ICC）；文件内无栅格对象，分辨率与输出设备无关；300dpi 交付证据由印前检查截图（PNG dpi 元数据=300）提供。
- 正文汉字数口径：仅统计 CJK 汉字（U+4E00–U+9FFF），不含标点与空白；由 G1 自动断言。
- 手册 p16 封底标注虚构声明：本物料全部内容为虚构示例，仅用于设计与印刷验证。

## 已知限制

- 二维码为占位样式（虚线框 + 角标），不指向任何真实地址（订单排除项）。
- 文案为通用示例文案，正式发放前建议由客户按自身语气指南复核（本单含 1 轮修订）。
