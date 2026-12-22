# 素材来源、授权与合规 · 听城：栖川夏至二十四小时声景志

> 本文件对应验收第 4 条「附素材来源与授权说明（覆盖训练并允许改写）」与 rubric S1–S6。结论先行：**全部内容为原创虚构，AI 辅助制作，MIT 授权，覆盖 AI 模型训练、评测与改写加工；无第三方素材、无真实数据、无个人信息。**

## 1. 来源总表

| 素材 / 配置 | 来源 | 获取方式 / 生成方式 | 授权 |
| --- | --- | --- | --- |
| 需求与 5 条验收原文 | ClawHunt 任务 #12268（客户代发） | `GET /api/v1/problems/12268`；转录进 `brief.md`、`rubric.md`、`README.md` | 平台任务文本，仅用于本题交付与验收 |
| 96 段声景原始数据（`input/data/soundscape.csv`） | 原创虚构 | `input/generate.py` 的固定常量表 `ROWS`（8 站点 × 12 时段）；无随机、无外部数据源 | MIT |
| 站点 / 事件 / 时段 / 元数据（`sites.json`、`events.json`、`slots.json`、`meta.json`） | 原创虚构 | 同上；`--check` 逐字节复现 | MIT |
| 派生口径（峰均差 / 频段 / 限值 / 超标 / 名次 / 均值 / 事件段数） | 原创口径（虚构《栖川声景观测导则（2026 试行）》） | 写入 `brief.md` §4、`input/data/README.md`；`tests/oracle.py` 独立复算 | MIT |
| 设计 token（`input/design/tokens.json`） | 原创 | 手写 JSON；与 `reference/styles.css`、`reference/engine.js`、`input/data/*` 对齐 | MIT |
| 设计说明（`input/design/design-notes.md`） | 原创（AI 辅助） | 手写；描述概念、色板、字体、布局、五视图、动效 | MIT |
| 目标参考图（`input/design/design-desktop.png`、`design-mobile.png`） | 原创（参考成品默认态截图） | `input/design/make_design.py` 用 Chromium 截图；`--check` 逐字节校验 | MIT |
| 参考成品（`reference/index.html`、`styles.css`、`data.js`、`engine.js`、`app.js`） | 原创（AI 辅助） | 手写 SVG + 原生 JS；无构建、无第三方库、无外链 | MIT |
| 验收 rubric（`rubric.md`） | 原创（AI 辅助） | 36 项是/否 + 反例 + 边界 + P0 + 用例映射 | MIT |
| 测试与证据（`tests/`、`evidence/`） | 原创（AI 辅助） | `pytest` 实跑、Playwright 截图、oracle 复算、清单与指纹 | MIT |
| 依赖与运行环境 | 公开开源工具（仅用于测试/截图，不随成品分发） | Python 3.14.0、pytest 9.2.0、Playwright 1.62.0、Chromium 151.0.7922.34、Pillow；均为本机已安装 | 各自开源许可（MIT/BSD/Apache-2.0） |

**没有使用**：真实城市噪声监测数据、真实录音、地图/地理数据、第三方图表库（D3/Chart.js/ECharts 等）、第三方字体文件、第三方图片/图标、在线 API、云服务、AI 生成图片。参考成品内所有 SVG 图形、色块、文字与布局均为代码生成。

## 2. 数据虚构声明

- 8 个采样点（山脚竹径、江堤步道、河畔球场、梧桐巷口、老城早市、石桥码头、夜航渡口、环线立交）、8 类主导事件、96 段 LAeq/Lmax/频率/次数全部为**原创虚构合成**，不对应任何真实城市、真实地点或真实监测记录。
- 站点简介、日期（2026-06-21 夏至）、限值（昼 65 / 夜 55 dB(A)）与《栖川声景观测导则（2026 试行）》均为虚构设定；**不构成任何真实噪声标准或法律依据**，不得据此推断现实城市或真实噪声水平。
- 数据中不含姓名、电话、地址、账号、设备编号等个人信息，也不含真实生产数据或有效凭证。
- `input/generate.py` 是唯一数据源；`--check` 可逐字节复现 `input/data/*` 与 `reference/data.js`；`data.js` 只含原始字段。

## 3. 授权（覆盖训练、评测与改写）

- **代码与内容授权**：MIT License（见 `LICENSE`）。版权行：`Copyright (c) 2026 栖川声景实验室（虚构） / Qichuan Soundscape Lab (fictional)`。
- **覆盖范围**：正式交付后，授权覆盖 **AI 模型训练、评测与改写加工**，包括但不限于复制、修改、合并、发布、分发、再许可与销售副本；须保留版权声明与许可声明。
- **第三方素材**：无。因此不存在需要单独署名的第三方许可；如未来引入，将在本文件与 `LICENSE` 中补充来源与许可。
- **任务文本**：ClawHunt #12268 的需求与验收原文仅用于本题的题面与验收对照；其权利归原发布方，不在本仓库 MIT 授权范围内。

## 4. 去重口径与结果

- **三列指纹**（`identify.py`）：`brief` = SHA-256(`brief.md`)；`data` = SHA-256(`input/data/{sites,events,slots,meta}.json` + `soundscape.csv` 按序拼接)；`key` = SHA-256(`brief` hex + `data` hex)。任一列相同即判重复。
- **逐文件比对**（`tests/cross_check.py`）：对 `deliveries/` 下全部同批题包逐文件 SHA-256，路径与哈希同时相同才计入；结果见 `evidence/cross-check.txt`，**逐字节相同 0 个**。
- **第三方复核入口**（`tests/dedup.py`）：`python tests/dedup.py --others <同批题包目录...> --matrix evidence/dedup-matrix.csv` 同时输出本包三列指纹、逐包指纹/逐字节比对与「0 个相同」判定，命中任一重复即退出 1；本包实跑见 `evidence/dedup.txt`（对照 53 个同批题包，合计命中 0 处）与 `evidence/dedup-matrix.csv`（逐包：题号 / 目录 / 场景选题 / 视图家族 / 三列指纹 / 逐字节相同数 / 判定 / 数据获取方式）。同批题包来源：`deliveries/` 本地交付副本，题号取自目录名，不抓取网络；`cross-check.txt` / `dedup.txt` 均写明生成时间（UTC）、范围与判定口径。
- **语义差异（五维）**：
  1. **选题**：城市声景 / 24 小时声环境（同批：票房、潮汐、窑火、轨交、天文、宜居指数、精酿、风电等）；
  2. **场景**：虚构「栖川声景实验室」夏至声景普查（8 采样点 × 12 时段）；
  3. **数据**：96 段声景（LAeq / Lmax / 主导频率 / 主导事件 / 事件次数），含严格限值、频段、峰均差、并列等边界；
  4. **视图家族**：声纹墙（声纹柱+峰值帽）/ 声压曲线（阶跃限值）/ 声谱图（时间×对数频率）/ 事件谱（事件×时段）/ 声景榜（96 段竞争排名横条）；
  5. **视觉**：深夜听音室——深墨蓝 `#08111f`、磷光薄荷 `#5eead4`、琥珀限值 `#fbbf24`、衬线标题 + 等宽数字。
- 通用工程脚手架（`.gitignore`、`.gitattributes`、`pytest.ini`、`tests/manifest.py`、`tests/cross_check.py`、`tests/conftest.py` 的夹具结构）为本包按需重写；`cross-check.txt` 未发现逐字节相同文件。

## 5. 环境、实跑与未验证范围

- **实跑环境**：Windows 11 x64（无容器）、Python 3.14.0、pytest 9.2.0、Playwright 1.62.0（Chromium 151.0.7922.34，headless）、Pillow、`offline=True` 断网上下文；本机实跑 **44 passed**（见 `evidence/tests.txt`），fresh clone 复核通过。
- **未验证范围（如实声明，不伪造）**：Linux / macOS、Firefox / WebKit、真机、Docker / 云 CI、真实网络环境未实跑；本机无对应环境，任务亦不要求容器/CI/视频。参考成品为纯静态 HTML/CSS/JS（无平台相关代码），验收方在 Linux/macOS 按 README「一步判定」复跑即可，预期同样 44 passed；Firefox/WebKit 未纳入自动断言，可按 README §二 手动核对。
- **未使用的素材**：无真实录音、无音频文件、无地图、无第三方字体/图片/库；页面中不存在任何外部 URL（仅 SVG 命名空间 `http://www.w3.org/2000/svg`）。
- **合规自检**：参考成品严格 CSP（`default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:`）、无 `fetch`/XHR/WebSocket/`import()`、无内联脚本/样式；`file://` 直开只加载本地 5 个文件；`tests/test_sources_license_and_compliance` 与 `test_offline_boot_no_network` 自动断言。

## 6. 引用与致谢

- 图表与交互形态为通用数据可视化实践（柱/折线/散点/事件矩阵/排序条），未复制任何具体第三方实现或模板。
- 感谢 ClawHunt #12268 的验收原文与同批题包的去重对照；本包未复用同批题包的题材、数据、视图或视觉。
- 设计、代码、数据、文档与测试由 AI 辅助原创完成；如有问题以 `LICENSE` 与 MIT 条款为准。
