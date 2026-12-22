# 输入素材（input/）· 做题者从这里开始

本目录是题目四部分中的「2. 输入素材」，与 `brief.md`（原始需求）、`reference/`（参考成品）、`rubric.md`（验收 rubric）配套。

```
input/
├── generate.py           # 唯一数据源（固定常量表；确定性、无外部依赖）
├── data/                 # 原始数据与元数据（做题者只应读取这里的原始字段）
│   ├── soundscape.csv    # 96 行 × 7 列：site,slot,laeq,lmax,freq,event,count
│   ├── sites.json        # 8 个采样点：id/name/short/kind/color/blurb
│   ├── events.json       # 8 类主导事件：id/name/short/color/desc
│   ├── slots.json        # 12 个时段、4 个时段段、限值、频段定义
│   ├── meta.json         # 标题、日期、单位、样本窗、虚构声明
│   └── README.md         # 数据字典、口径与边界样例
└── design/               # 设计 token 与目标参考图
    ├── tokens.json       # 色板 / 字体 / 布局 / 动效 / 组件 token
    ├── design-notes.md   # 设计说明（概念、五视图、动效、组件）
    ├── design-desktop.png# 1440×960 目标参考图（默认态：声纹墙 · 18–20）
    ├── design-mobile.png # 390×844 目标参考图
    └── make_design.py    # 重建/校验参考图（--check 与参考成品默认态逐字节比对）
```

## 数据口径（详见 `data/README.md` 与 `brief.md` §4）

- 原始字段：`site`（s1–s8）、`slot`（1–12，两小时一段，1 = 00–02）、`laeq`（dB(A)，1 位小数）、`lmax`（dB(A)，1 位小数）、`freq`（Hz，1/3 倍频程中心频率）、`event`（8 类主导事件）、`count`（10 分钟采样窗内事件次数）。
- 派生：峰均差 `Lmax − LAeq`；频段（低 <250 / 中 250–2000 / 高 ≥2000）；时段段（夜/晨/昼/暮）；限值（昼 65 / 夜 55，严格大于才超标）；竞争排名（LAeq 降序，并列同名次、后续跳号）；站点/时段均值（half-up 1 位小数）。
- 全部为**虚构合成**数据：无真实录音、无真实位置、无个人信息；不得据此推断现实城市或真实噪声水平。

## 重建与校验

```sh
python input/generate.py --check       # 数据与生成器逐字节一致
python input/generate.py --print       # 打印派生口径与关键读数
python input/design/make_design.py --check  # 设计稿与参考成品默认态逐字节一致
```

`generate.py` 是唯一数据源；不要手改 `data/*` 或 `reference/data.js`，改数据请改 `generate.py` 的常量表后重跑。
