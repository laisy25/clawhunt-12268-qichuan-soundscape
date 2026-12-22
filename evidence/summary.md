# 证据汇总 · 听城：栖川夏至二十四小时声景志（ClawHunt #12268）

> 交付仓库：https://github.com/laisy25/clawhunt-12268-qichuan-soundscape （public，MIT）。
> 本文件为人工汇总；所有数字以 `evidence/oracle.txt`（独立复算）与 `evidence/tests.txt`（实跑输出）为准。

## 1. 交付一句话

为虚构「栖川声景实验室」交一道「图表切换过渡 · Visual Coding SVG 与动画 · 专家」题：8 个虚构采样点 × 12 个两小时时段 = 96 段声景，同一批 96 个标记在**声纹墙 / 声压曲线 / 声谱图 / 事件谱 / 声景榜**五视图间连续变形（600ms、可打断、可播放、可导出），附 36 项是/否 rubric、独立 oracle 与 44 项离线验收。

## 2. 四部分与支撑材料

| 部分 | 文件 | 规模 |
| --- | --- | --- |
| 原始需求 | `brief.md` | 三轮演进 R1–R3 + §4 验收契约（数据/口径/五视图几何/DOM/动效/URL/导出/响应式/不做清单） |
| 输入素材 | `input/` | `soundscape.csv` 96 行 × 7 列；`sites/events/slots/meta.json`；`tokens.json`、`design-notes.md`、`design-desktop.png`（1440×960）、`design-mobile.png`（390×844）、`make_design.py`；`generate.py` 唯一数据源 |
| 参考成品 | `reference/` | `index.html` + `styles.css` + `data.js` + `engine.js` + `app.js`；零构建、零网络、无第三方库、严格 CSP |
| 验收 rubric | `rubric.md` | 36 项是/否（V8 / F12 / Q10 / S6）+ 反例 + 边界 + 验收原文对照 + 需求→测试映射 + P0 |
| 支撑 | `tests/`、`evidence/`、`README.md`、`SOURCES.md`、`LICENSE`、`identify.py` | 44 项测试；独立 oracle；截图/导出/渲染/清单/指纹/去重 |

## 3. 关键读数（独立复算）

- 96 段均值 **56.9** dB(A)；夜间 **49.3**、昼间 **60.7**；最响 **76.8**（环线立交 18–20 车流，`#1`）；最静 **34.2**（山脚竹径 04–06 虫鸣，`#96`）。
- 峰值最高 **91.9**、最大峰均差 **19.5**（环线立交 14–16 施工：91.9−72.4）；最小峰均差 **2.2**（山脚竹径 04–06：36.4−34.2）。
- 超标 **27** 段（夜 8 / 昼 19）；55.0 与 65.0 两段不超标（严格大于）；站点超标 0/0/1/0/3/5/6/12。
- 并列 **19 组**：72.6 两段 `#4`；69.8 两段 `#10`；58.4 三段 `#44`；46.8 两段 `#79`；44.2 两段 `#86`；末位 34.2 为 `#96`。
- 事件段数：车流 18、人声 17、虫鸣 16、水声 13、鸟鸣 9、施工 9、音乐 7、风叶 7；鸟鸣/施工并列第 5，音乐/风叶并列第 7。
- 频段：低频 37、中频 34、高频 25；边界 250 → 中频、2000 → 高频、63 → 低频、6300 → 高频。
- 均值 half-up：江堤步道 50.8（50.75）、00–02 时段 49.9（49.85）。
- 站点均值 43.2 / 50.8 / 54.9 / 56.5 / 58.6 / 60.6 / 62.5 / 68.2；时段均值 49.9 / 48.1 / 47.2 / 59.1 / 62.0 / 60.7 / 61.1 / 61.4 / 63.5 / 63.4 / 54.7 / 51.9。

## 4. 测试与实跑

- 命令：`python -m pytest -q`（包根）；**44 passed**（12 项题包/数据 + 32 项离线 Playwright）。完整输出见 `evidence/tests.txt`。
- 其它校验：`python input/generate.py --check`（6 文件一致）、`python input/design/make_design.py --check`（2 文件逐字节一致）、`python tests/manifest.py --check`（清单与磁盘一致）、`python tests/dump_oracle.py`、`python tests/capture_evidence.py`。
- 环境：Windows 11 x64、Python 3.14.0、pytest 9.2.0、Playwright 1.62.0（Chromium 151.0.7922.34，headless）、Pillow；`offline=True` 断网上下文。
- 导出样例：SVG 1200×840（`export-wave-h10.svg` 等 5 件 + 渲染图）、CSV **96 行 × 14 列**（`export-sample.csv`，UTF-8 BOM + CRLF + 全字段引号）。
- 截图：桌面五视图 + 换时段 + 选站点（8 张）、手机全页（3 张，390×844 @2x）；渲染图 2 张。
- 去重：`evidence/cross-check.txt` 对 `deliveries/` 下同批题包逐文件 SHA-256，**逐字节相同 0 个**；`tests/dedup.py --others <同批目录>` 一条命令复核（三列指纹 + 逐字节，0 个相同），结果见 `evidence/dedup.txt`（对照 53 个同批题包，合计命中 0 处）；`identify.py` 三列指纹无相同项。
- 未验证范围：Linux / macOS、Firefox / WebKit、真机、Docker / 云 CI 未实跑（本机无对应环境，任务不要求）；参考成品为纯静态页面，验收方按 README「一步判定」复跑即可。

## 5. 授权与合规

- 全部数据、站点、事件、文案、设计、参考成品、测试为**原创虚构**（AI 辅助制作）；不含真实录音、位置、个人信息、有效凭证或第三方素材。
- **MIT** 授权（`LICENSE`），覆盖 AI 模型训练、评测与改写加工；来源与授权说明见 `SOURCES.md`。
- 参考成品：严格 CSP、`file://` 零请求、无外链/第三方库/内联脚本；`tests/test_sources_license_and_compliance` 与 `test_offline_boot_no_network` 自动断言。
- 与同批题包不重复：声景题材 + 五视图家族（声纹墙/声压曲线/声谱图/事件谱/声景榜）+ 深夜听音室视觉；与风电、天文、宜居、票房、潮汐、窑火、轨交、精酿等均不同。

## 6. 交付清单（evidence/）

`tests.txt`、`oracle.txt`、`identify.txt`、`cross-check.txt`、`dedup.txt`、`dedup-matrix.csv`、`summary.md`、`MANIFEST.sha256`、`desktop-{wave,curve,spectrum,score,board}.png`、`desktop-wave-slot9.png`、`desktop-curve-s5.png`、`desktop-board-s5.png`、`mobile-{wave,board,score}-full.png`、`export-{wave-h10,curve-h09,spectrum-h08,score-h09,board-h10}.svg`、`export-sample.csv`、`export-{wave,board}-render.png`。
