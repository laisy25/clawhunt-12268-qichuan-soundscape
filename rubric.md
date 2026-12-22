# 验收 rubric · 听城：栖川夏至二十四小时声景志

> 给验收方：本 rubric 对**视觉、功能、定量、来源**四类各给出可判定的「是 / 否」条件，每条附反例/边界与对应用例；用例均在 `tests/test_story.py` 中可复跑（`python -m pytest -q`，44 项）。
> 判定方式：逐条核对「是」条件；任一条 P0 项为「否」即不达标。所有数字以 `tests/oracle.py`（独立复算）与 `evidence/oracle.txt` 为准。

## 一、视觉（V，8 项）

| 编号 | 达标条件（是 / 否） | 反例 / 边界 | 对应用例 |
| --- | --- | --- | --- |
| V1 | 是：五视图图形语言各不相同——声纹墙=竖向声纹柱+上下横帽；声压曲线=8 条站点折线+96 点+阶跃限值；声谱图=时间×对数频率散点+三段频带底色；事件谱=8 事件行×12 时段列的圆角方块；声景榜=3 列×32 行排序横条。否：任一视图退化为柱状图/表格，或两视图图形相同 | 把声谱图也画成 8 条折线（与曲线重复）；把事件谱画成热力格（与声谱图重复） | `test_wave_geometry_matches_oracle`、`test_curve_geometry_matches_oracle`、`test_spectrum_geometry_matches_oracle`、`test_score_geometry_matches_oracle`、`test_board_geometry_ties_and_labels` |
| V2 | 是：标记颜色 = 主导事件 8 色；站点折线颜色 = 站点 8 色；琥珀 `#fbbf24` 仅用于限值线与播放态；薄荷 `#5eead4` 仅用于选中/强调；无额外装饰色参与编码。否：同一事件在不同视图颜色不同，或站点线用事件色 | 事件「车流」在声纹墙是珊瑚色、在事件谱变成橙色；站点线全用同一种灰色导致 8 条线无法区分 | `test_legend_event_order_and_slot_buttons`、`test_curve_geometry_matches_oracle`、`test_caps_lines_labels_visibility` |
| V3 | 是：页面层级清晰——顶栏品牌/日期、Hero 标题+导语、六张 KPI、图表主区 + 侧栏三卡、折叠数据表、页脚口径；深墨蓝底 `#08111f` + 薄荷强调；桌面 1440×960 下 KPI 六列一行、主区左右分栏。否：KPI 换行错位、侧栏掉到图表下方、或页面出现整页横滚 | 1440 宽时 KPI 只有 4 张一行、2 张掉到第二行；侧栏被挤到图表下方 | `test_desktop_viewport_layout`、`test_default_state_and_kpis` |
| V4 | 是：选中态在五视图都可见——选中时段薄荷色带（榜单隐藏色带、选中段白描边）；选中标记白描边 1.6；选站点时该站 12 段满透明、其余 0.22；曲线选中线宽 3.0 / 其余 0.16；榜单未选站点时全部 1。否：选中后没有任何视觉差异，或榜单里色带仍显示 | 选中时段后 96 个标记完全一样；选站点后其他站仍 0.62 没有压暗 | `test_site_selection_and_highlight_all_views`、`test_slot_switch_and_band`、`test_board_geometry_ties_and_labels` |
| V5 | 是：图内文字齐全且不互相遮挡——声纹墙站点名+均值、时段刻度、日段标签；曲线限值标签与 y/x 刻度；声谱图频段带底标签与 8 个频率刻度；事件谱行名+段数；榜单 #名次/站点简称/dB；1440×960 设计稿下无重叠截断。否：限值标签压在线上看不清、榜单站点名溢出条外、频段标签被点遮住 | 声谱图频段标签直接压在 4k 气泡上无底色；榜单 34.2 的「竹径」写到条外 | `test_wave_geometry_matches_oracle`、`test_curve_geometry_matches_oracle`、`test_spectrum_geometry_matches_oracle`、`test_score_geometry_matches_oracle`、`test_board_geometry_ties_and_labels` |
| V6 | 是：声纹墙能一眼读出响度差——最响 76.8 的柱高约为最静 34.2 的 9 倍以上；横帽标出 Lmax 且 Lmax > 80 dB 时封顶；同一行是一条站点的 24 小时波形。否：柱高差异被压缩到看不出，或横帽与柱同高 | 把 30–80 dB 映射成 40–80 导致最静段几乎为 0；横帽固定在柱顶 | `test_wave_geometry_matches_oracle`、`test_caps_lines_labels_visibility` |
| V7 | 是：390×844 手机布局成立——单栏、KPI 两列、tab 五等分、时段按钮 6 列 × 2 行、图表 338×380、榜单 4 列 × 24 行、图例换行不溢出、无整页横滚。否：手机出现横向滚动条、图表高度仍为 560、榜单仍是 3 列 | 390 宽时 svg 宽 962 撑出横滚；榜单标签（站点名/dB）在手机上互相压字 | `test_mobile_layout_and_touch` |
| V8 | 是：导出 SVG 是完整海报——1200×840、品牌/标题/副题、当前视图静态层、图例（站点线色 + 事件段数）、来源行、虚构声明；96 标记与当前视图几何一致；可独立打开且非空白。否：导出缺图例/来源行、缺峰值帽或站点线、或独立打开报错 | 导出声纹墙时漏掉 96 个峰值帽；导出榜单时把色带也画进去 | `test_export_svg_wave`、`test_export_svg_all_views` |

## 二、功能（F，12 项）

| 编号 | 达标条件（是 / 否） | 反例 / 边界 | 对应用例 |
| --- | --- | --- | --- |
| F1 | 是：`file://` 离线直开；只加载本地 5 个文件（index/styles/data/engine/app）；零网络请求、零 console/page 错误；严格 CSP 生效。否：出现外链请求、内联脚本被 CSP 拦下、或启动报错 | 用 `style="..."` 内联样式触发 CSP 报错；用 CDN 引入字体/图表库 | `test_offline_boot_no_network`、`test_sources_license_and_compliance` |
| F2 | 是：默认态为声纹墙 · 18–20；hash `#view=wave&slot=10`；六 KPI、站点图例（顺序/均值/颜色）、事件图例（顺序/段数）与 oracle 一致；96 标记全部可见。否：默认视图/时段不对，或 KPI/图例顺序与数据不符 | 默认落在声压曲线；事件图例按定义顺序而非段数降序 | `test_default_state_and_kpis`、`test_legend_event_order_and_slot_buttons` |
| F3 | 是：5 个视图 tab 可点击/键盘切换；标题、眉题、副题、提示、看点、静态层与 body 状态同步；20 组两两切换均正确。否：切换后标题或静态层仍是旧视图 | 切到声谱图但 `static-wave` 仍 opacity 1，出现两层叠画 | `test_transition_all_pairs`、`test_keyboard_tabs_slots_and_shortcuts`、`test_caps_lines_labels_visibility` |
| F4 | 是：12 个时段按钮与 `←/→/Home/End` 均可切换并回绕；标题、看点、站点当前读数、色带、hash 同步；夜间时段限值 55 生效。否：时段切换后站点档案「当前时段读数」不更新 | 切到 04–06 后站点档案仍显示 18–20 的读数；时段按钮不显示夜/晨/昼/暮 | `test_slot_switch_and_band`、`test_keyboard_tabs_slots_and_shortcuts`、`test_insights_match_oracle_all_views` |
| F5 | 是：连续变形——96 个标记是同一批 `<path>`，切换只改几何/属性不重建 DOM；600ms easeOutCubic；线条每帧由标记中心重算；峰值帽/榜单标签/色带/静态层随帧插值；收束后无残留 rAF。否：切换时重建 96 个节点、动画瞬间完成、或收束后仍在抖动 | 用 `innerHTML` 重建 mark-layer；在 200ms 时标记已在终点 | `test_transition_continuity_and_timing`、`test_dom_identity_and_mark_inventory`、`test_slot_transition_midframe` |
| F6 | 是：过渡中再次切换从当前插值帧重入（点击瞬间位置不跳）；连点只保留最后目标；收束后与 oracle 一致且不再变化。否：打断时闪回起点或跳到旧目标；连点后停在中间视图 | 波→榜 250ms 时切曲线，标记瞬间跳回波起点；连点 3 次后视图停在榜而非最后的事件谱 | `test_transition_interruption_and_rapid_switch`、`test_slot_transition_midframe` |
| F7 | 是：点击图例/标记选中站点；12 段满透明 + 白描边、其余 0.22；曲线选中线 3.0/1.0、其余 1.8/0.16；榜单同步；再点图例/同标记或 Esc 取消；点标记同时定位时段。否：只能选图例不能点标记；选站点后曲线未加粗 | 点击 s5-h05 只改时段不选站点；Esc 清不掉站点 | `test_site_selection_and_highlight_all_views`、`test_site_detail_all_sites` |
| F8 | 是：悬停任意标记出 tooltip，含站点、时段、LAeq、Lmax、峰均差、主导事件 × 次数、主导频率 · 频段、限值 · 是否超标、全天名次 · 本时段第 N 响；移出/点击隐藏；不超出图表区域。否：tooltip 缺字段、数值与 oracle 不符、或跑到图表外 | 悬停最静段 s1-h03 显示「超标」；tooltip 覆盖到页面外 | `test_tooltip_content_and_hide` |
| F9 | 是：播放/暂停按钮与 Space/P；1× 1400ms、0.5× 2800ms、2× 700ms；12→1 循环；手动改时段重置计时；播放中切视图不打断；暂停后不再推进。否：速度选择不影响间隔、或不循环 | 2× 仍按 1400ms 推进；播放中切视图后停止播放 | `test_play_pause_speed_and_loop`、`test_keyboard_tabs_slots_and_shortcuts` |
| F10 | 是：深链加载恢复（view/slot/site）；操作 `replaceState` 不堆历史；`hashchange` 生效；非法值逐项回退并写回规范 hash；缺省项补齐。否：初始 hash 为空时不写规范 hash；非法 hash 后页面停在非法状态 | `#view=pie&slot=99&site=s9` 后 hash 仍是 `#view=pie...`；每次点击 history 长度 +1 | `test_hash_deeplink_and_history` |
| F11 | 是：复制链接写入含当前 hash 的完整 URL 并提示；剪贴板拒绝且 execCommand 失败时显示「复制失败…手动复制」；SVG 1200×840 自包含；CSV 96×14 BOM+CRLF+全引号；均与当前视图/时段无关（CSV）。否：复制的是不带 hash 的地址；失败时静默 | 复制后 toast 显示但剪贴板为空；CSV 用 LF 或未加 BOM | `test_copy_link_and_fallback`、`test_export_svg_wave`、`test_export_svg_all_views`、`test_export_csv_exact` |
| F12 | 是：数据表默认折叠；展开后 12 列 × 96 行逐格等于 oracle；27 个超标行有标记（`row-exceed`）；55.0 / 65.0 两行不标；表内局部横滚、不撑破页面；可收起。否：表格顺序/数值与 oracle 不一致，或展开后整页横滚 | 把 s7-h03（55.0）标成超标；表头缺「超标」列 | `test_data_table_matches_oracle`、`test_mobile_layout_and_touch` |

## 三、定量（Q，10 项）

| 编号 | 达标条件（是 / 否） | 反例 / 边界 | 对应用例 |
| --- | --- | --- | --- |
| Q1 | 是：96 行 × 7 列原始数据自洽——8×12 网格完整、LAeq/Lmax 1 位小数、`Lmax > LAeq`、`freq` 为 1/3 倍频程中心、事件合法、count 1–64；`generate.py --check` 逐字节复现；`data.js` 只含原始字段。否：数据缺行/重复、派生值写进 CSV、或 `--check` 失败 | 在 `soundscape.csv` 里多写一列 `rank`；把 `lmax` 写成 `laeq` 相等 | `test_data_integrity_and_schema`、`test_data_reproducible_from_generator` |
| Q2 | 是：峰均差 = Lmax − LAeq；最大 19.5（环线立交 14–16 施工：91.9−72.4），最小 2.2（山脚竹径 04–06 虫鸣：36.4−34.2）；无浮点尾差。否：用浮点直接相减出现 19.499999；或把最大峰均差记成 16.2 | 用 `float` 相减后 `toFixed` 前未处理；把 14–16 施工的 19.5 与 16–18 施工的 16.2 弄混 | `test_oracle_boundaries_ties_and_limits`、`test_oracle_formats_and_kpis` |
| Q3 | 是：频段按 `<250 / 250–2000 / ≥2000` 划分；250 Hz 归中频（江堤 00–02、球场 18–20、码头 20–22），2000 Hz 归高频（竹径 16–18），63 Hz 归低频（立交 02–04）；全频段 37/34/25。否：把 250 归低频、把 2000 归中频 | 用 `<=250` 判低频导致 250 进低频；把 2000 判中频 | `test_oracle_boundaries_ties_and_limits`、`test_spectrum_geometry_matches_oracle` |
| Q4 | 是：限值昼 65 / 夜 55；**严格大于**才算超标；55.0（渡口 04–06）与 65.0（渡口 12–14）不超标；55.8（码头 22–24）超标；总 27（夜 8 / 昼 19）；站点超标 0/0/1/0/3/5/6/12；时段超标 [2,2,1,2,2,2,2,3,4,3,1,3]。否：用 `>=` 导致 55.0/65.0 被算超标；或昼夜限值颠倒 | 把 55.0 算作超标得到 28 段；夜间用 65 限值 | `test_oracle_boundaries_ties_and_limits`、`test_oracle_formats_and_kpis` |
| Q5 | 是：竞争排名（LAeq 降序、并列同名次、后续跳号）；72.6 两段并列第 4；69.8 两段并列第 10；58.4 三段并列第 44；46.8 两段并列第 79；44.2 两段并列第 86；末位 34.2 为第 96；共 19 组并列；榜单标签逐条与 oracle 一致。否：并列占两个名次导致后续不跳号；或把 58.4 三段排成 #44/#45/#46 | 并列后下一名给 #5 而非 #6；末位给 #95 | `test_board_geometry_ties_and_labels`、`test_oracle_boundaries_ties_and_limits` |
| Q6 | 是：均值 half-up——江堤步道 50.75→50.8；00–02 时段 49.85→49.9；全天 56.9、夜间 49.3、昼间 60.7；站点均值 [43.2,50.8,54.9,56.5,58.6,60.6,62.5,68.2]；时段均值 [49.9,48.1,47.2,59.1,62.0,60.7,61.1,61.4,63.5,63.4,54.7,51.9]；最闹站点/时段与最静站点/时段正确。否：用银行家舍入得 50.7/49.8；或把 16–18（63.5）与 18–20（63.4）弄反 | Python `round(50.75,1)=50.7`（银行家舍入）；用未加权平均算夜间 | `test_oracle_boundaries_ties_and_limits`、`test_oracle_formats_and_kpis`、`test_insights_match_oracle_all_views` |
| Q7 | 是：事件段数 车流 18、人声 17、虫鸣 16、水声 13、鸟鸣 9、施工 9、音乐 7、风叶 7；鸟鸣/施工并列第 5，音乐/风叶并列第 7；事件谱行序按段数降序、同数按定义顺序；方块半边长随 √count。否：事件谱行序按定义顺序；或把并列事件拆成 5/6/7/8 | 行序为 车流/人声/鸟鸣/水声/施工/音乐/虫鸣/风叶（定义序）；把 9 段两队排成 5、6 | `test_oracle_boundaries_ties_and_limits`、`test_score_geometry_matches_oracle`、`test_insights_match_oracle_all_views` |
| Q8 | 是：五视图标记几何与 §4.5 公式一致（页内 962×560 与导出 1200×840 两种画布，误差 ≤0.08px）；声纹墙柱高/横帽、曲线 y 线性、声谱图 log 位置与站点微移、事件谱行/半径、榜单列/行/条长比例均逐项对账。否：任一视图几何与公式有 >0.1px 偏差或比例不对 | 声谱图用线性频率轴；榜单条长未减基准 10 导致比例失真 | `test_wave_geometry_matches_oracle`、`test_curve_geometry_matches_oracle`、`test_spectrum_geometry_matches_oracle`、`test_score_geometry_matches_oracle`、`test_board_geometry_ties_and_labels` |
| Q9 | 是：CSV 96 行 × 14 列逐格等于 oracle（BOM+CRLF+全引号）；数据表 96 行 × 12 列逐格等于 oracle；导出 SVG 几何与 1200×840 布局一致（padTop 140 / padBottom 104）；切换视图/时段后 CSV 字节一致。否：CSV 行序按榜单而非时段；或导出 SVG 仍用页内 560 高布局 | CSV 按名次排序；导出 SVG 用 962×560 坐标 | `test_export_csv_exact`、`test_data_table_matches_oracle`、`test_export_svg_wave`、`test_export_svg_all_views` |
| Q10 | 是：看点/站点档案/tooltip 数字与 oracle 一致——5 视图 × 6 时段（含 04–06、22–24 边界）× 站点态；8 站点档案（均值/夜昼/极值/超标/主导事件/当前时段读数）；tooltip 覆盖最响 76.8 与最静 34.2 两段。否：看点数与视图无关（不随视图变化）；站点档案缺少夜/昼或超标拆分 | 声压曲线看点仍写声纹墙的「峰值最高 84.2」；站点档案把 12 段超标写成 8 段 | `test_insights_match_oracle_all_views`、`test_site_detail_all_sites`、`test_tooltip_content_and_hide` |

## 四、来源与合规（S，6 项）

| 编号 | 达标条件（是 / 否） | 反例 / 边界 | 对应用例 |
| --- | --- | --- | --- |
| S1 | 是：全部数据、站点、事件、文案为原创虚构；无真实录音、真实位置、个人信息、真实生产数据或有效凭证；`meta.json` 与页脚有虚构声明。否：使用真实城市/真实噪声数据/真实人名或联系方式 | 把某真实城市噪声监测站数据改名后放入；站点简介含真实商户电话 | `test_sources_license_and_compliance`、`test_data_integrity_and_schema` |
| S2 | 是：素材与代码来源可追溯——`SOURCES.md` 列数据（generate.py/soundscape.csv）、设计（tokens/design-notes/参考图）、文案、参考成品、测试、依赖、授权；`generate.py` 为唯一数据源。否：数据无来源说明、手改数据文件、或引用不明第三方素材 | 设计稿来自网上图片但未注明许可；`soundscape.csv` 与 `generate.py` 不一致 | `test_sources_license_and_compliance`、`test_data_reproducible_from_generator`、`test_design_assets_and_tokens` |
| S3 | 是：MIT 授权覆盖 AI 模型训练、评测与改写加工；`LICENSE` 含完整 MIT 文本与版权行；`SOURCES.md` 明示授权范围。否：只写「仅供学习」或禁止改写/训练 | LICENSE 写 CC-BY-NC（禁止商用/改写）；SOURCES 未提训练与改写 | `test_sources_license_and_compliance` |
| S4 | 是：无第三方库/字体/图片/地图/外链；参考成品仅本地 5 个文件；严格 CSP；无 `fetch`/XHR/WebSocket；无内联脚本/样式。否：引入 D3/Chart.js/在线字体；或 CSP 含 `unsafe-inline` | `script-src 'self' 'unsafe-inline'`；引用 Google Fonts | `test_offline_boot_no_network`、`test_sources_license_and_compliance` |
| S5 | 是：与同批已交题包不重复——三列指纹（brief/data/key）无相同；逐文件 SHA-256 比对 0 个相同；选题（声景）、场景（栖川声景实验室）、数据（96 段声景）、视图家族（声纹墙/声压曲线/声谱图/事件谱/声景榜）、视觉（深夜听音室/薄荷/琥珀）五维均不同。否：复用同批题包的数据/视图/视觉或逐字节复制文件 | 与 #12278 票房同用「日榜/走势/份额/价座/名次」；直接复制 sibling 的 styles.css | `test_identify_and_dedup`、`test_sources_license_and_compliance` |
| S6 | 是：交付可复现——`generate.py --check`、`make_design.py --check`、`manifest.py --check`、`pytest -q`（44 项）均通过；证据与 `MANIFEST.sha256` 一致；fresh clone 复核通过；README 含一步判定与限制声明。否：证据缺失、清单与磁盘不一致、或测试未实跑 | evidence/tests.txt 只有「TODO」；manifest 与磁盘不一致 | `test_evidence_bundle`、`test_readme_acceptance_and_commands`、`test_design_assets_and_tokens`、`test_data_reproducible_from_generator` |

## 五、验收原文对照

| 验收原文（ClawHunt #12268） | 对应交付物 / 证据 | rubric 条目 | 对应用例 |
| --- | --- | --- | --- |
| 1 一道完整的题：原始需求、输入素材、参考成品、rubric 四部分齐全，放一个目录/仓库 | `brief.md`、`input/`、`reference/`、`rubric.md` 同处仓库；`MANIFEST.sha256`；仓库 URL | V1–V8、F1–F12、Q1–Q10、S1–S6 全部 | `test_four_parts_present`、`test_brief_contract_and_requirements`、`test_evidence_bundle` |
| 2 参考成品能在干净环境启动运行，与原始需求逐条对应，达可交付水准 | 离线成品 + 五视图/手机/选中态截图 + 导出 SVG/CSV + 44 项测试 | V1–V8、F1–F12、Q8–Q10 | `test_offline_boot_no_network`、`test_default_state_and_kpis`、`test_transition_all_pairs`、`test_export_svg_all_views` |
| 3 rubric 对视觉、功能、定量结果各有可判定（是/否）的达标条件 | `rubric.md` 36 项（V8/F12/Q10/S6）+ 反例 + 边界 + P0 + 用例映射 | V1–V8、F1–F12、Q1–Q10 | `test_rubric_has_yes_no_items_in_three_families_and_test_mapping`、`test_oracle_boundaries_ties_and_limits`、`test_insights_match_oracle_all_views` |
| 4 附素材来源与授权说明（覆盖训练并允许改写） | `SOURCES.md`、`LICENSE`（MIT）；全原创虚构 | S1–S6 | `test_sources_license_and_compliance`、`test_design_assets_and_tokens` |
| 5 属指定场景与题型，不与其他单重复 | 图表切换过渡 · Visual Coding SVG 与动画 · 专家；声景题材；`cross-check.txt` 0 相同 | V1–V2、Q8、S5 | `test_identify_and_dedup`、`test_brief_contract_and_requirements` |

## 六、需求 → 测试映射（速查）

| 需求块 | 用例 |
| --- | --- |
| 数据/口径/边界（§4.1–4.4） | `test_data_integrity_and_schema`、`test_data_reproducible_from_generator`、`test_oracle_boundaries_ties_and_limits`、`test_oracle_formats_and_kpis` |
| 五视图几何（§4.5） | `test_wave_geometry_matches_oracle`、`test_curve_geometry_matches_oracle`、`test_spectrum_geometry_matches_oracle`、`test_score_geometry_matches_oracle`、`test_board_geometry_ties_and_labels`、`test_caps_lines_labels_visibility` |
| 选中/色带/透明度（§4.6） | `test_slot_switch_and_band`、`test_site_selection_and_highlight_all_views`、`test_board_geometry_ties_and_labels` |
| DOM 契约（§4.7） | `test_dom_identity_and_mark_inventory`、`test_legend_event_order_and_slot_buttons`、`test_default_state_and_kpis` |
| 动效/播放/打断（§4.8） | `test_transition_continuity_and_timing`、`test_transition_interruption_and_rapid_switch`、`test_transition_all_pairs`、`test_slot_transition_midframe`、`test_play_pause_speed_and_loop`、`test_reduced_motion_instant` |
| 看点/档案/提示（§4.9） | `test_insights_match_oracle_all_views`、`test_site_detail_all_sites`、`test_tooltip_content_and_hide` |
| 深链/复制（§4.10–4.11） | `test_hash_deeplink_and_history`、`test_copy_link_and_fallback` |
| 导出/数据表（§4.11） | `test_export_svg_wave`、`test_export_svg_all_views`、`test_export_csv_exact`、`test_data_table_matches_oracle` |
| 手机/桌面/无障碍/重排（§4.12） | `test_mobile_layout_and_touch`、`test_desktop_viewport_layout`、`test_accessibility_contract`、`test_resize_relayout` |
| 题包/来源/去重/证据 | `test_four_parts_present`、`test_rubric_has_yes_no_items_in_three_families_and_test_mapping`、`test_sources_license_and_compliance`、`test_design_assets_and_tokens`、`test_identify_and_dedup`、`test_evidence_bundle`、`test_readme_acceptance_and_commands`、`test_brief_contract_and_requirements` |

## 七、P0 达标线

**P0（必须全部为「是」）**：V1、V2、V4、V5、V7、V8；F1、F2、F4、F5、F6、F7、F9、F11、F12；Q1、Q2、Q3、Q4、Q5、Q6、Q8、Q9；S1、S3、S4、S5、S6。
**P1（应当为「是」，可记录为已知限制）**：V3、V6；F3、F8、F10；Q7、Q10；S2。
**判定**：P0 任一条为「否」→ 不达标；P1 全部为「是」且 P0 全过 → 达标。所有 P0 项均有自动用例覆盖（见上表），可一键复跑。

## 八、关键边界样例（验收时请手点/手算核对）

1. **并列名次**：声景榜中 72.6 两段都是 `#4`（下一段 72.4 为 `#6`）；58.4 三段都是 `#44`；末位 34.2 为 `#96`。
2. **严格大于**：夜航渡口 04–06 为 55.0 dB(A)（夜间限值 55.0）→ tooltip 显示「未超标」，CSV「否」；12–14 为 65.0（昼间限值 65.0）→「未超标」；石桥码头 22–24 为 55.8 →「超标」。
3. **频段边界**：江堤步道 00–02 水声 250 Hz → 中频；山脚竹径 16–18 鸟鸣 2000 Hz → 高频；环线立交 02–04 车流 63 Hz → 低频。
4. **均值 half-up**：江堤步道 50.8（50.75）；00–02 时段 49.9（49.85）；全天 56.9（56.90625）。
5. **峰均差**：环线立交 14–16 施工 Δ19.5（91.9−72.4，最大）；山脚竹径 04–06 虫鸣 Δ2.2（36.4−34.2，最小）。
6. **事件并列**：鸟鸣与施工各 9 段并列第 5；音乐与风叶各 7 段并列第 7；事件谱行序为 车流、人声、虫鸣、水声、鸟鸣、施工、音乐、风叶。
7. **最响/最静**：环线立交 18–20 车流 76.8 为 `#1`；山脚竹径 04–06 虫鸣 34.2 为 `#96`。
8. **打断**：声纹墙 → 声景榜，约 250ms 时切声压曲线，标记从当前帧继续，不回到声纹墙起点。

## 九、反例与判定说明

- **反例**列给出的是「应判否」的典型实现；验收时若发现该现象，直接判「否」，不必再争。
- **口径**：所有数值以 `tests/oracle.py` 独立复算为准；`tests/oracle.py` 只读 `input/data/`，不引用 `reference/` 代码。
- **证据**：`evidence/oracle.txt` 给出全部关键读数、并列组、边界与几何口径；`evidence/tests.txt` 为 44 项实跑输出；`evidence/cross-check.txt` 为跨题包逐文件比对；`evidence/MANIFEST.sha256` 为全包清单。
- **复跑**：`python -m pytest -q`（44 passed）；`python input/generate.py --check`；`python input/design/make_design.py --check`；`python tests/manifest.py --check`。
