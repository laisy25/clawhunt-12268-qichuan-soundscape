#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重建 evidence/oracle.txt：独立复算的关键读数、边界、并列、均值与 CSV 样例。

用法（包根）：
    python tests/dump_oracle.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import oracle as O  # noqa: E402

OUT = ROOT / "evidence" / "oracle.txt"


def main() -> int:
    lines = []
    ag = O.AGG
    lines += [
        "听城 · 栖川夏至二十四小时声景志 — 独立复算（oracle）",
        "数据：input/data/soundscape.csv（96 行 = 8 采样点 × 12 两小时时段）",
        "口径：见 brief.md §4 / tests/oracle.py 文件头；本文件由 tests/dump_oracle.py 重建。",
        "",
        "== 一、全天关键读数 ==",
        f"96 段均值 = {O.fmt1(ag['mean'])} dB(A)（总和 5463.0 ÷ 96 = 56.90625 → 56.9）",
        f"夜间均值 = {O.fmt1(ag['night_mean'])} dB(A)（slot 12,1,2,3 共 32 段）",
        f"昼间均值 = {O.fmt1(ag['day_mean'])} dB(A)（slot 4–11 共 64 段）",
        f"最响片段 = {O.fmt1(ag['max'])} dB(A)（{ag['loudest']['site_name']} {ag['loudest']['slot_label']} {ag['loudest']['event_name']}，#{ag['loudest']['rank']}）",
        f"最静片段 = {O.fmt1(ag['min'])} dB(A)（{ag['quietest']['site_name']} {ag['quietest']['slot_label']} {ag['quietest']['event_name']}，#{ag['quietest']['rank']}）",
        f"峰值最高 = {O.fmt1(ag['max_lmax'])} dB(A)（{ag['peak']['site_name']} {ag['peak']['slot_label']} {ag['peak']['event_name']}）",
        f"最大峰均差 = {O.fmt1(ag['max_delta'])} dB（{ag['max_delta_row']['site_name']} {ag['max_delta_row']['slot_label']} {ag['max_delta_row']['event_name']}）",
        f"最小峰均差 = {O.fmt1(ag['min_delta'])} dB（{ag['min_delta_row']['site_name']} {ag['min_delta_row']['slot_label']} {ag['min_delta_row']['event_name']}）",
        f"超标片段 = {ag['exceed']} 段（夜间 {ag['night_exceed']} / 昼间 {ag['day_exceed']}；严格大于限值）",
        f"最高频 = {ag['hi_freq']} Hz（{ag['hi_freq_row']['site_name']} {ag['hi_freq_row']['slot_label']} {ag['hi_freq_row']['event_name']}）",
        f"最低频 = {ag['lo_freq']} Hz（{ag['lo_freq_row']['site_name']} {ag['lo_freq_row']['slot_label']} {ag['lo_freq_row']['event_name']}）",
        f"最闹站点 = {O.SITE_BY_ID[ag['loud_site']]['name']}（均值 {O.fmt1(O.AGG['by_site'][ag['loud_site']]['mean'])}）；最静站点 = {O.SITE_BY_ID[ag['quiet_site']]['name']}（{O.fmt1(O.AGG['by_site'][ag['quiet_site']]['mean'])}）",
        f"最闹时段 = {O.SLOT_BY_NUM[ag['loud_slot']]['label']}（均值 {O.fmt1(O.AGG['by_slot'][ag['loud_slot']]['mean'])}）；最静时段 = {O.SLOT_BY_NUM[ag['quiet_slot']]['label']}（{O.fmt1(O.AGG['by_slot'][ag['quiet_slot']]['mean'])}）",
        "",
        "== 二、KPI 六卡 ==",
    ]
    for k, v in O.kpis().items():
        lines.append(f"{k} = {v}")
    lines += [
        "",
        "== 三、站点聚合（half-up 1 位小数） ==",
        "站点 | 均值 | 夜均 | 昼均 | 最高 | 最低 | 超标(夜/昼) | 主导事件",
    ]
    for s in O.SITES:
        b = ag["by_site"][s["id"]]
        lines.append(f"{s['id']} {s['name']} | {O.fmt1(b['mean'])} | {O.fmt1(b['night_mean'])} | {O.fmt1(b['day_mean'])} | {O.fmt1(b['max'])} | {O.fmt1(b['min'])} | {b['exceed']}（{b['night_exceed']}/{b['day_exceed']}） | {b['top_event']['name']} {b['top_event']['count']}")
    lines += [
        "",
        "== 四、时段聚合 ==",
        "时段 | 均值 | 超标 | 最响 | 最静 | 峰值最高 | 频段(低/中/高)",
    ]
    for sl in O.SLOTS:
        b = ag["by_slot"][sl["slot"]]
        lines.append(f"h{sl['slot']:02d} {sl['label']} | {O.fmt1(b['mean'])} | {b['exceed']} | {b['loudest']['site_name']} {O.fmt1(b['loudest']['laeq'])} | {b['quietest']['site_name']} {O.fmt1(b['quietest']['laeq'])} | {b['peak']['site_name']} {O.fmt1(b['peak']['lmax'])} | {b['band_count']['low']}/{b['band_count']['mid']}/{b['band_count']['high']}")
    lines += [
        "",
        "== 五、事件段数与频段 ==",
        "事件： " + "；".join(f"{e['name']} {e['count']} 段（并列第 {e['rank']}）" for e in O.EVENT_COUNTS),
        "频段： " + "；".join(f"{b['name']} {b['count']} 段" for b in O.BAND_COUNTS),
        f"并列事件：鸟鸣与施工各 9 段（第 5）；音乐与风叶各 7 段（第 7）",
        "",
        "== 六、竞争排名与并列（LAeq 降序；并列同名次、后续跳号） ==",
        f"并列组数 = {len(O.TIE_GROUPS)}；因并列而占用的额外名次 = {O.TIE_TOTAL}；末位名次 = {O.BOARD[-1]['rank']}",
    ]
    for g in O.TIE_GROUPS:
        names = "、".join(f"{r['site_name']} {r['slot_label']}" for r in g["rows"])
        lines.append(f"#{g['rank']:>2} {O.fmt1(g['laeq'])} × {len(g['rows'])}：{names}")
    lines += ["", "== 七、榜单前 12 与末 6 =="]
    for r in O.BOARD[:12]:
        lines.append(f"#{r['rank']:>2} {O.fmt1(r['laeq'])} {r['site_name']} {r['slot_label']} {r['event_name']}（Δ{O.fmt1(r['delta'])}，{ {'low':'低频','mid':'中频','high':'高频'}[r['band']] }）")
    lines.append("…")
    for r in O.BOARD[-6:]:
        lines.append(f"#{r['rank']:>2} {O.fmt1(r['laeq'])} {r['site_name']} {r['slot_label']} {r['event_name']}（Δ{O.fmt1(r['delta'])}，{ {'low':'低频','mid':'中频','high':'高频'}[r['band']] }）")
    lines += [
        "",
        "== 八、边界样例 ==",
        "限值严格大于：",
        f"  s7-h03 04–06 夜：LAeq 55.0，限值 55.0 → 未超标（相等不算）",
        f"  s7-h07 12–14 昼：LAeq 65.0，限值 65.0 → 未超标（相等不算）",
        f"  s6-h12 22–24 夜：LAeq 55.8，限值 55.0 → 超标",
        f"  s5-h05 08–10 昼：LAeq 71.6，限值 65.0 → 超标",
        "频段边界：",
        f"  s2-h01 00–02 水声 250 Hz → 中频（250 归中频）",
        f"  s3-h10 18–20 音乐 250 Hz → 中频；s6-h11 20–22 水声 250 Hz → 中频",
        f"  s1-h09 16–18 鸟鸣 2000 Hz → 高频（2000 归高频）",
        f"  s8-h02 02–04 车流 63 Hz → 低频；s1-h02 02–04 虫鸣 6300 Hz → 高频",
        "均值 half-up：",
        f"  江堤步道 609.0 ÷ 12 = 50.75 → 50.8；00–02 时段 398.8 ÷ 8 = 49.85 → 49.9",
        f"  全天 5463.0 ÷ 96 = 56.90625 → 56.9；夜间 1576.2 ÷ 32 = 49.25625 → 49.3；昼间 3886.8 ÷ 64 = 60.73125 → 60.7",
        "峰均差：",
        f"  s8-h08 14–16 施工：91.9 − 72.4 = 19.5（最大）；s1-h03 04–06 虫鸣：36.4 − 34.2 = 2.2（最小）",
        "",
        "== 九、CSV 期望（96 行 × 14 列；UTF-8 BOM + CRLF + 全字段引号） ==",
        "列：" + "、".join(O.CSV_COLS),
        "首行：" + " | ".join(O.csv_rows()[0]),
        "末行：" + " | ".join(O.csv_rows()[-1]),
        "边界行：",
        "  s7-h03：" + " | ".join([r for r in O.csv_rows() if r[2] == "s7" and r[0] == "3"][0]),
        "  s7-h07：" + " | ".join([r for r in O.csv_rows() if r[2] == "s7" and r[0] == "7"][0]),
        "  s8-h08：" + " | ".join([r for r in O.csv_rows() if r[2] == "s8" and r[0] == "8"][0]),
        "",
        "== 十、几何口径（brief.md §4.6；供 tests/test_story.py 与实现独立对账） ==",
        "桌面画布（页内）：W = 图表容器宽，H = 560；边距 left 64 / right W−24 / top 64 / bottom H−44；列宽 colW = (right−left)/12",
        "导出画布：1200×840；left 64 / right 1176 / top 140 / bottom 736（padBottom 104）",
        "声纹墙：行=站点（8 等分），列=时段；柱高 h = max(4, (LAeq−30)/50 × laneH)，laneH = laneBand×0.76；柱宽 18；峰值帽半高 = (clamp(Lmax,30,80)−30)/50 × laneH/2 + 1.2",
        "声压曲线：x = 时段中心，y = y1 − (LAeq−30)/50 × (y1−y0)，半径 4.6；站点线 12 点；限值阶梯 55→65（06:00）→55（22:00）",
        "声谱图：x = 时段中心 + (站点序−3.5)×subStep，subStep = min(9, colW×0.105)；y 按 log(63–6300 Hz)；半径 3.8 + (LAeq−34)/43×3.6",
        "事件谱：行=事件（段数降序），列=时段+站点微移；半边长 = 3.0 + 4.2×√(count/64)，圆角 min(半径,3.2)",
        "声景榜：3 列 × 32 行；条长 = 10 + (LAeq−30)/50 × barMax；条高 = min(13, rowH×0.56)；标签含 #名次 / 站点简称 / LAeq",
        "选中：未选站点时选中时段标记 opacity 1、其余 0.62（榜单全部 1）；选站点时该站 1、其余 0.22；选中标记白描边 1.6",
        "动效：600ms easeOutCubic；打断从当前插值帧重入；减少动态 0ms；播放 1× = 1400ms/时段",
    ]
    text = "\n".join(lines) + "\n"
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(text.encode("utf-8"))
    print(f"[ok] evidence/oracle.txt（{len(lines)} 行）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
