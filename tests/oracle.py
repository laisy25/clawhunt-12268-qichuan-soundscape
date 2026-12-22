#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立复算（oracle）：只读 input/data/ 原始字段，不引用 reference/ 任何代码。

口径与 brief.md §4 一致：
  峰均差     = Lmax − LAeq（1 位小数）
  频段       = 低频 <250 Hz；中频 250 ≤ f < 2000 Hz；高频 ≥2000 Hz
  时段段     = 夜 22:00–06:00（slot 12,1,2,3）；晨 06:00–10:00（4,5）；昼 10:00–16:00（6,7,8）；暮 16:00–22:00（9,10,11）
  限值       = 昼间 65 dB(A)（slot 4–11）；夜间 55 dB(A)（slot 12,1,2,3）；严格大于才计超标
  名次       = LAeq 降序竞争排名（并列同名次、后续跳号；同值按站点顺序、时段升序排表）
  站点/时段均值 = 四舍五入（half-up）保留 1 位小数（如 50.75 → 50.8、49.85 → 49.9）
  事件段数   = 各主导事件出现的段数，降序、同数按事件定义顺序；竞争排名
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "input" / "data"

Y_MIN, Y_MAX = 30.0, 80.0
F_MIN, F_MAX = 63.0, 6300.0


def _load():
    sites = json.loads((DATA / "sites.json").read_text(encoding="utf-8"))["sites"]
    events = json.loads((DATA / "events.json").read_text(encoding="utf-8"))["events"]
    slots_raw = json.loads((DATA / "slots.json").read_text(encoding="utf-8"))
    meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
    with (DATA / "soundscape.csv").open(encoding="utf-8", newline="") as fh:
        raw = list(csv.DictReader(fh))
    return sites, events, slots_raw, meta, raw


SITES, EVENTS, SLOTS_RAW, META, RAW = _load()
SLOTS = sorted(SLOTS_RAW["slots"], key=lambda x: x["slot"])
DAYPARTS = SLOTS_RAW["dayparts"]
LIMITS = SLOTS_RAW["limits"]
BANDS = SLOTS_RAW["bands"]
SITE_BY_ID = {s["id"]: s for s in SITES}
EVENT_BY_ID = {e["id"]: e for e in EVENTS}
SLOT_BY_NUM = {s["slot"]: s for s in SLOTS}
SITE_ORDER = {s["id"]: i for i, s in enumerate(SITES)}
EVENT_ORDER = {e["id"]: i for i, e in enumerate(EVENTS)}


def half_up(x: float, nd: int = 1) -> float:
    """非负 half-up 到 nd 位小数。"""
    m = 10 ** nd
    return math.floor(x * m + 0.5 + 1e-9) / m


def fmt1(x: float) -> str:
    return f"{half_up(x):.1f}"


def band_of(freq: int) -> str:
    if freq < 250:
        return "low"
    if freq < 2000:
        return "mid"
    return "high"


def limit_of(slot: int) -> float:
    return 55.0 if slot in (12, 1, 2, 3) else 65.0


def part_of(slot: int) -> str:
    if slot == 12 or slot <= 3:
        return "night"
    if slot <= 5:
        return "dawn"
    if slot <= 8:
        return "day"
    return "dusk"


def key_of(site: str, slot: int) -> str:
    return f"{site}-h{slot:02d}"


def derive():
    rows = []
    for r in RAW:
        laeq = round(float(r["laeq"]), 1)
        lmax = round(float(r["lmax"]), 1)
        freq = int(r["freq"])
        slot = int(r["slot"])
        lim = limit_of(slot)
        rows.append({
            "key": key_of(r["site"], slot),
            "site": r["site"],
            "slot": slot,
            "laeq": laeq,
            "lmax": lmax,
            "freq": freq,
            "event": r["event"],
            "count": int(r["count"]),
            "delta": round((round(lmax * 10) - round(laeq * 10)) / 10, 1),
            "band": band_of(freq),
            "part": part_of(slot),
            "limit": lim,
            "exceed": laeq > lim,
            "site_name": SITE_BY_ID[r["site"]]["name"],
            "site_short": SITE_BY_ID[r["site"]]["short"],
            "site_idx": SITE_ORDER[r["site"]],
            "event_name": EVENT_BY_ID[r["event"]]["name"],
            "slot_label": SLOT_BY_NUM[slot]["label"],
        })
    # 竞争排名：LAeq 降序；同值按站点顺序、时段升序排表。
    ordered = sorted(rows, key=lambda r: (-r["laeq"], r["site_idx"], r["slot"]))
    prev_val = None
    prev_rank = 0
    for i, r in enumerate(ordered):
        if prev_val is not None and r["laeq"] == prev_val:
            r["rank"] = prev_rank
        else:
            r["rank"] = i + 1
            prev_val = r["laeq"]
            prev_rank = i + 1
    # 时段内名次（并列同名次）
    for sl in SLOTS:
        group = [r for r in rows if r["slot"] == sl["slot"]]
        for r in group:
            r["slot_rank"] = 1 + sum(1 for x in group if x["laeq"] > r["laeq"])
    by_key = {r["key"]: r for r in rows}
    # 表/CSV 顺序：时段升序、站点顺序
    rows_ordered = sorted(rows, key=lambda r: (r["slot"], r["site_idx"]))
    # 榜单顺序
    board = sorted(rows, key=lambda r: (r["rank"], r["site_idx"], r["slot"]))
    return rows, rows_ordered, board, by_key


ROWS, ROWS_ORDERED, BOARD, BY_KEY = derive()


def mean_laeq(rows) -> float:
    return half_up(sum(round(r["laeq"] * 10) for r in rows) / 10 / len(rows))


def build_aggregates():
    by_site = {}
    for s in SITES:
        rs = [r for r in ROWS if r["site"] == s["id"]]
        night = [r for r in rs if r["part"] == "night"]
        day = [r for r in rs if r["part"] != "night"]
        sorted_rs = sorted(rs, key=lambda r: (-r["laeq"], r["slot"]))
        ev_count = {}
        for r in rs:
            ev_count[r["event"]] = ev_count.get(r["event"], 0) + 1
        top_event = None
        for e in EVENT_COUNTS:
            if ev_count.get(e["id"]):
                top_event = {"id": e["id"], "name": e["name"], "count": ev_count[e["id"]]}
                break
        by_site[s["id"]] = {
            "mean": mean_laeq(rs),
            "night_mean": mean_laeq(night),
            "day_mean": mean_laeq(day),
            "max": sorted_rs[0]["laeq"],
            "min": sorted_rs[-1]["laeq"],
            "loudest": sorted_rs[0],
            "quietest": sorted_rs[-1],
            "exceed": sum(1 for r in rs if r["exceed"]),
            "night_exceed": sum(1 for r in night if r["exceed"]),
            "day_exceed": sum(1 for r in day if r["exceed"]),
            "top_event": top_event,
            "rows": sorted(rs, key=lambda r: r["slot"]),
        }
    by_slot = {}
    for sl in SLOTS:
        rs = [r for r in ROWS if r["slot"] == sl["slot"]]
        sorted_rs = sorted(rs, key=lambda r: (-r["laeq"], r["site_idx"]))
        peak = sorted(rs, key=lambda r: (-r["lmax"], r["site_idx"]))[0]
        by_slot[sl["slot"]] = {
            "mean": mean_laeq(rs),
            "exceed": sum(1 for r in rs if r["exceed"]),
            "loudest": sorted_rs[0],
            "quietest": sorted_rs[-1],
            "peak": peak,
            "band_count": {b: sum(1 for r in rs if r["band"] == b) for b in ("low", "mid", "high")},
            "event_count": {e["id"]: sum(1 for r in rs if r["event"] == e["id"]) for e in EVENTS},
        }
    night = [r for r in ROWS if r["part"] == "night"]
    day = [r for r in ROWS if r["part"] != "night"]
    loudest = BOARD[0]
    quietest = BOARD[-1]
    peak_row = sorted(ROWS, key=lambda r: (-r["lmax"], r["site_idx"], r["slot"]))[0]
    max_delta = sorted(ROWS, key=lambda r: (-r["delta"], r["site_idx"], r["slot"]))[0]
    min_delta = sorted(ROWS, key=lambda r: (r["delta"], r["site_idx"], r["slot"]))[0]
    hi_freq = sorted(ROWS, key=lambda r: (-r["freq"], r["site_idx"], r["slot"]))[0]
    lo_freq = sorted(ROWS, key=lambda r: (r["freq"], r["site_idx"], r["slot"]))[0]
    loud_site = sorted(SITES, key=lambda s: (-by_site[s["id"]]["mean"], SITE_ORDER[s["id"]]))[0]
    quiet_site = sorted(SITES, key=lambda s: (by_site[s["id"]]["mean"], SITE_ORDER[s["id"]]))[0]
    loud_slot = sorted(SLOTS, key=lambda s: (-by_slot[s["slot"]]["mean"], s["slot"]))[0]
    quiet_slot = sorted(SLOTS, key=lambda s: (by_slot[s["slot"]]["mean"], s["slot"]))[0]
    return {
        "by_site": by_site,
        "by_slot": by_slot,
        "total": len(ROWS),
        "mean": mean_laeq(ROWS),
        "night_mean": mean_laeq(night),
        "day_mean": mean_laeq(day),
        "max": loudest["laeq"],
        "min": quietest["laeq"],
        "max_lmax": peak_row["lmax"],
        "max_delta": max_delta["delta"],
        "min_delta": min_delta["delta"],
        "exceed": sum(1 for r in ROWS if r["exceed"]),
        "night_exceed": sum(1 for r in night if r["exceed"]),
        "day_exceed": sum(1 for r in day if r["exceed"]),
        "hi_freq": hi_freq["freq"],
        "lo_freq": lo_freq["freq"],
        "loud_site": loud_site["id"],
        "quiet_site": quiet_site["id"],
        "loud_slot": loud_slot["slot"],
        "quiet_slot": quiet_slot["slot"],
        "loudest": loudest,
        "quietest": quietest,
        "peak": peak_row,
        "max_delta_row": max_delta,
        "min_delta_row": min_delta,
        "hi_freq_row": hi_freq,
        "lo_freq_row": lo_freq,
    }


EVENT_COUNTS = sorted(
    [{"id": e["id"], "name": e["name"], "count": sum(1 for r in ROWS if r["event"] == e["id"]), "index": i} for i, e in enumerate(EVENTS)],
    key=lambda x: (-x["count"], x["index"]),
)
for _i, _e in enumerate(EVENT_COUNTS):
    _e["rank"] = 1 + sum(1 for x in EVENT_COUNTS if x["count"] > _e["count"])
EVENT_RANK = {e["id"]: e["rank"] for e in EVENT_COUNTS}
EVENT_ORDER_SORTED = [e["id"] for e in EVENT_COUNTS]
BAND_COUNTS = [{"id": b["id"], "name": b["name"], "count": sum(1 for r in ROWS if r["band"] == b["id"])} for b in BANDS]
TIE_GROUPS = []
_seen_rank = {}
for r in BOARD:
    _seen_rank.setdefault(r["rank"], []).append(r)
TIE_GROUPS = [{"rank": k, "laeq": v[0]["laeq"], "rows": v} for k, v in sorted(_seen_rank.items()) if len(v) > 1]
TIE_TOTAL = sum(len(g["rows"]) - 1 for g in TIE_GROUPS)
AGG = build_aggregates()


def kpis():
    ag = AGG
    top, second, third = EVENT_COUNTS[0], EVENT_COUNTS[1], EVENT_COUNTS[2]
    return {
        "kpi-mean": fmt1(ag["mean"]),
        "kpi-mean-sub": f"夜间 {fmt1(ag['night_mean'])} / 昼间 {fmt1(ag['day_mean'])}",
        "kpi-loudest": fmt1(ag["loudest"]["laeq"]),
        "kpi-loudest-sub": f"{ag['loudest']['site_name']} · {ag['loudest']['slot_label']} · {ag['loudest']['event_name']}",
        "kpi-exceed": str(ag["exceed"]),
        "kpi-exceed-sub": f"夜间 {ag['night_exceed']} / 昼间 {ag['day_exceed']}（严格大于限值）",
        "kpi-peak": fmt1(ag["max_lmax"]),
        "kpi-peak-sub": f"{ag['peak']['site_name']} · {ag['peak']['slot_label']} · {ag['peak']['event_name']}（Δ{fmt1(ag['max_delta'])}）",
        "kpi-event": top["name"],
        "kpi-event-unit": f"{top['count']} 段",
        "kpi-event-sub": f"{second['name']} {second['count']} / {third['name']} {third['count']}",
        "kpi-quietest": fmt1(ag["quietest"]["laeq"]),
        "kpi-quietest-sub": f"{ag['quietest']['site_name']} · {ag['quietest']['slot_label']} · {ag['quietest']['event_name']}",
    }


# ======================================================================
# 几何（与 brief.md §4.6 的布局规范一致；独立于 reference/engine.js 实现）
# ======================================================================

def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def frac(v):
    return clamp((v - Y_MIN) / (Y_MAX - Y_MIN), 0.0, 1.0)


def freq_frac(freq):
    return clamp(math.log(freq / F_MIN) / math.log(F_MAX / F_MIN), 0.0, 1.0)


def plot_params(W, H, compact=False, pad_top=None, pad_bottom=None):
    top = pad_top if pad_top is not None else (52 if compact else 64)
    bottom = H - (pad_bottom if pad_bottom is not None else (36 if compact else 44))
    left = 42 if compact else 64
    right = W - (10 if compact else 24)
    return {"x0": left, "x1": right, "y0": top, "y1": bottom, "colW": (right - left) / 12.0}


def slot_left(P, slot):
    return P["x0"] + (slot - 1) * P["colW"]


def slot_cx(P, slot):
    return P["x0"] + (slot - 0.5) * P["colW"]


def y_of(P, v):
    return P["y1"] - frac(v) * (P["y1"] - P["y0"])


def y_of_freq(P, freq):
    return P["y1"] - freq_frac(freq) * (P["y1"] - P["y0"])


def expected_opacity(row, view, slot, site):
    if site:
        return 1.0 if row["site"] == site else 0.22
    if view == "board":
        return 1.0
    return 1.0 if row["slot"] == slot else 0.62


def expected_selected(row, slot, site):
    if site:
        return row["site"] == site
    return row["slot"] == slot


def expected_layout(view, slot, site, W, H, compact=False, pad_top=None, pad_bottom=None):
    """返回 {marks, caps, lines, labels, band} 的期望几何（全部 96 个 key）。"""
    P = plot_params(W, H, compact, pad_top, pad_bottom)
    x0, x1, y0, y1, colW = P["x0"], P["x1"], P["y0"], P["y1"], P["colW"]
    sub = min(3.0 if compact else 9.0, colW * 0.105)
    marks, caps, labels = {}, {}, {}
    lines = {s["id"]: {"opacity": 0.0, "width": 1.8} for s in SITES}

    if view == "wave":
        lane_band = (y1 - y0) / 8.0
        lane_h = lane_band * (0.72 if compact else 0.76)
        bar_w = min(7 if compact else 18, colW * (0.30 if compact else 0.32))
        for i, s in enumerate(SITES):
            cy = y0 + (i + 0.5) * lane_band
            for sl in SLOTS:
                r = BY_KEY[key_of(s["id"], sl["slot"])]
                h = max(3 if compact else 4, frac(r["laeq"]) * lane_h)
                cx = slot_cx(P, sl["slot"])
                marks[r["key"]] = {"x": cx - bar_w / 2, "y": cy - h / 2, "w": bar_w, "h": h, "r": min(bar_w / 2, h / 2)}
                peak_half = max(3, frac(r["lmax"]) * lane_h / 2 + 1.2)
                caps[r["key"]] = {"cx": cx, "cy": cy, "halfW": bar_w / 2 + (3 if compact else 5), "topY": cy - peak_half, "botY": cy + peak_half, "opacity": 1.0}
    elif view == "curve":
        rad = 3.0 if compact else 4.6
        for r in ROWS:
            cx = slot_cx(P, r["slot"])
            cy = y_of(P, r["laeq"])
            marks[r["key"]] = {"x": cx - rad, "y": cy - rad, "w": 2 * rad, "h": 2 * rad, "r": rad}
        for s in SITES:
            sel = bool(site) and s["id"] == site
            lines[s["id"]] = {"opacity": (1.0 if sel else 0.16) if site else 0.68, "width": 3.0 if sel else 1.8}
    elif view == "spectrum":
        for r in ROWS:
            cx = slot_cx(P, r["slot"]) + (r["site_idx"] - 3.5) * sub
            cy = y_of_freq(P, r["freq"])
            rad = (2.2 + (r["laeq"] - 34) / 43 * 2.0) if compact else (3.8 + (r["laeq"] - 34) / 43 * 3.6)
            marks[r["key"]] = {"x": cx - rad, "y": cy - rad, "w": 2 * rad, "h": 2 * rad, "r": rad}
    elif view == "score":
        row_h = (y1 - y0) / 8.0
        for r in ROWS:
            i = EVENT_ORDER_SORTED.index(r["event"])
            cy = y0 + (i + 0.5) * row_h
            cx = slot_cx(P, r["slot"]) + (r["site_idx"] - 3.5) * sub
            rad = (2.0 + 2.8 * math.sqrt(r["count"] / 64.0)) if compact else (3.0 + 4.2 * math.sqrt(r["count"] / 64.0))
            marks[r["key"]] = {"x": cx - rad, "y": cy - rad, "w": 2 * rad, "h": 2 * rad, "r": min(rad, 3.2)}
    elif view == "board":
        cols = 4 if compact else 3
        rows_per = 24 if compact else 32
        gap = 8 if compact else 18
        bx0 = 10 if compact else 28
        bx1 = W - (10 if compact else 26)
        cw = (bx1 - bx0 - (cols - 1) * gap) / cols
        rh = (y1 - y0) / rows_per
        rank_w = 14 if compact else 24
        db_w = 0 if compact else 54
        base = 6 if compact else 10
        bar_max = cw - rank_w - db_w - base - (4 if compact else 8)
        bar_h = min(7 if compact else 13, rh * 0.56)
        for idx, r in enumerate(BOARD):
            c, i = divmod(idx, rows_per)
            col_x = bx0 + c * (cw + gap)
            cy = y0 + (i + 0.5) * rh
            bw = max(8 if compact else 12, base + frac(r["laeq"]) * bar_max)
            bx = col_x + rank_w
            marks[r["key"]] = {"x": bx, "y": cy - bar_h / 2, "w": bw, "h": bar_h, "r": min(bar_h / 2, 3.0)}
            labels[r["key"]] = {"x": col_x + rank_w - (3 if compact else 5), "y": cy + (2.6 if compact else 3.6), "sx": bx + 6, "dx": bx + bw + 6, "opacity": 1.0}

    if view != "wave":
        for r in ROWS:
            m = marks[r["key"]]
            cx, cy = m["x"] + m["w"] / 2, m["y"] + m["h"] / 2
            caps[r["key"]] = {"cx": cx, "cy": cy, "halfW": 0.0, "topY": cy, "botY": cy, "opacity": 0.0}
    if view != "board":
        for r in ROWS:
            m = marks[r["key"]]
            cx, cy = m["x"] + m["w"] / 2, m["y"] + m["h"] / 2
            labels[r["key"]] = {"x": cx, "y": cy, "sx": cx, "dx": cx, "opacity": 0.0}
    band = {
        "x": slot_left(P, slot),
        "y": y0 - (6 if compact else 8),
        "w": colW,
        "h": (y1 - y0) + (12 if compact else 16),
        "opacity": 0.0 if view == "board" else 1.0,
    }
    return {"marks": marks, "caps": caps, "lines": lines, "labels": labels, "band": band, "plot": P}


# ======================================================================
# 看点期望（与 brief.md §4.9 的文案口径一致；测试断言关键 token）
# ======================================================================

def insight_tokens(view, slot, site=""):
    ss = AGG["by_slot"][slot]
    sl = SLOT_BY_NUM[slot]
    ag = AGG
    toks = [sl["label"], f"均值 {fmt1(ss['mean'])} dB(A)", f"{ss['exceed']} 段超标",
            f"{ss['loudest']['site_name']} {fmt1(ss['loudest']['laeq'])} 最响",
            f"{ss['quietest']['site_name']} {fmt1(ss['quietest']['laeq'])} 最静"]
    if site:
        s = SITE_BY_ID[site]
        row = BY_KEY[key_of(site, slot)]
        toks += [f"已选「{s['name']}」", f"{fmt1(row['laeq'])} dB(A)", row["event_name"],
                 f"本时段第 {row['slot_rank']} 响", f"全天第 {row['rank']} 名",
                 f"全天均值 {fmt1(AGG['by_site'][site]['mean'])}"]
    if view == "wave":
        pk = ss["peak"]
        toks += ["声纹柱高 = LAeq", "横帽 = Lmax", f"峰值最高 {fmt1(pk['lmax'])}", pk["site_name"], pk["event_name"], f"Δ{fmt1(pk['delta'])}"]
    elif view == "curve":
        toks += [f"全天最闹时段 {SLOT_BY_NUM[ag['loud_slot']]['label']}（{fmt1(AGG['by_slot'][ag['loud_slot']]['mean'])}）",
                 f"最静 {SLOT_BY_NUM[ag['quiet_slot']]['label']}（{fmt1(AGG['by_slot'][ag['quiet_slot']]['mean'])}）",
                 "55 / 65 dB(A)", "严格大于"]
    elif view == "spectrum":
        bc = ss["band_count"]
        toks += [f"低频 {bc['low']} / 中频 {bc['mid']} / 高频 {bc['high']}",
                 f"全天低频 {BAND_COUNTS[0]['count']}、中频 {BAND_COUNTS[1]['count']}、高频 {BAND_COUNTS[2]['count']} 段",
                 "63–6300 Hz"]
    elif view == "score":
        toks += ["本时段事件构成", f"全天{EVENT_COUNTS[0]['name']} {EVENT_COUNTS[0]['count']} 段居首"]
        for e in EVENT_COUNTS:
            if ss["event_count"].get(e["id"]):
                toks.append(f"{e['name']} {ss['event_count'][e['id']]}")
        toks += ["9 段并列（鸟鸣、施工）", "7 段并列（音乐、风叶）"]
    elif view == "board":
        top3 = " / ".join(fmt1(r["laeq"]) for r in BOARD[:3])
        toks += ["96 段按 LAeq 降序", f"前三 {top3}", f"并列 {len(TIE_GROUPS)} 组", "72.6 2 段并列第 4", "58.4 3 段并列第 44",
                 f"末位 {fmt1(ag['quietest']['laeq'])}", ag["quietest"]["site_name"], ag["quietest"]["event_name"]]
    return toks


# ======================================================================
# CSV / 表格 / 导出期望
# ======================================================================

CSV_COLS = ["时段", "时段标签", "站点", "站点名", "LAeq(dB(A))", "Lmax(dB(A))", "峰均差(dB)", "主导频率(Hz)", "频段", "主导事件", "事件次数", "限值(dB(A))", "超标", "名次"]


def csv_rows():
    out = []
    for r in ROWS_ORDERED:
        band_name = {"low": "低频", "mid": "中频", "high": "高频"}[r["band"]]
        out.append([
            str(r["slot"]), r["slot_label"], r["site"], r["site_name"], fmt1(r["laeq"]), fmt1(r["lmax"]), fmt1(r["delta"]),
            str(r["freq"]), band_name, r["event_name"], str(r["count"]), fmt1(r["limit"]), "是" if r["exceed"] else "否", str(r["rank"]),
        ])
    return out


def table_rows():
    """数据表行：时段、采样点、LAeq、Lmax、峰均差、主导频率、频段、主导事件、事件次数、限值、超标、名次。"""
    out = []
    for r in csv_rows():
        out.append([r[1], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11], r[12], "#" + r[13]])
    return out


def export_name(view, slot):
    return f"qichuan-soundscape-2026-{view}-h{slot:02d}.svg"
