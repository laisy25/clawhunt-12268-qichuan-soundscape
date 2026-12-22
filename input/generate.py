#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""听城 · 栖川夏至二十四小时声景志 — 输入数据生成器（确定性、无外部依赖）。

用法：
  python input/generate.py            # 重建 input/data/* 与 reference/data.js
  python input/generate.py --check    # 只校验现有文件与生成器一致（不写盘）
  python input/generate.py --print    # 打印派生口径与关键读数（设计/复核用）

数据全部为虚构：8 个采样点 × 12 个两小时时段 = 96 段声景（2026-06-21 夏至，00:00–24:00）。
原始字段只有 LAeq、Lmax、主导频率、主导事件、事件次数；峰均差、频段、时段段、
限值、超标、名次、站点/时段均值均由口径推导（见 input/README.md 与 brief.md §4）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "input" / "data"
REF = ROOT / "reference"

SEED_NOTE = "固定常量表（非随机）；本文件即唯一数据源"

SITES = [
    {"id": "s1", "name": "山脚竹径", "short": "竹径", "kind": "山径", "color": "#5eead4",
     "blurb": "城市边缘的竹径，白天有鸟，入夜只剩虫鸣与风叶。"},
    {"id": "s2", "name": "江堤步道", "short": "江堤", "kind": "滨江", "color": "#67e8f9",
     "blurb": "江水拍岸，晨跑者的脚步和鸟鸣一起醒来。"},
    {"id": "s3", "name": "河畔球场", "short": "球场", "kind": "社区", "color": "#7dd3fc",
     "blurb": "白天是球场，入夜是邻里人声与一场露天音乐。"},
    {"id": "s4", "name": "梧桐巷口", "short": "巷口", "kind": "老街", "color": "#93c5fd",
     "blurb": "梧桐树下的巷口，一天到晚都有人经过。"},
    {"id": "s5", "name": "老城早市", "short": "早市", "kind": "市集", "color": "#c4b5fd",
     "blurb": "清晨五点开秤，人声把整条街叫醒。"},
    {"id": "s6", "name": "石桥码头", "short": "码头", "kind": "码头", "color": "#f0abfc",
     "blurb": "石桥下的水声，和码头上的装卸声叠在一起。"},
    {"id": "s7", "name": "夜航渡口", "short": "渡口", "kind": "渡口", "color": "#fda4af",
     "blurb": "末班渡船靠岸，音乐、人声和晚风一起靠岸。"},
    {"id": "s8", "name": "环线立交", "short": "立交", "kind": "交通", "color": "#fdba74",
     "blurb": "车流昼夜不息，午后还有一段施工的高峰值。"},
]

EVENTS = [
    {"id": "traffic", "name": "车流", "short": "车", "color": "#ff6b6b",
     "desc": "机动车通行、怠速与鸣笛"},
    {"id": "voices", "name": "人声", "short": "人", "color": "#fbbf24",
     "desc": "交谈、叫卖、呼喊与人群"},
    {"id": "insects", "name": "虫鸣", "short": "虫", "color": "#2dd4bf",
     "desc": "蟋蟀、蝉与夜间鸣虫"},
    {"id": "water", "name": "水声", "short": "水", "color": "#38bdf8",
     "desc": "江流、拍岸与码头水声"},
    {"id": "birds", "name": "鸟鸣", "short": "鸟", "color": "#a3e635",
     "desc": "晨昏鸟类的鸣叫"},
    {"id": "construction", "name": "施工", "short": "工", "color": "#fb923c",
     "desc": "机械作业、敲击与短时高尖峰"},
    {"id": "music", "name": "音乐", "short": "乐", "color": "#c084fc",
     "desc": "露天演出、店铺与渡口播放的音乐"},
    {"id": "wind", "name": "风叶", "short": "风", "color": "#cbd5e1",
     "desc": "风穿过竹叶、梧桐与旗绳"},
]

# 12 个两小时时段：1 = 00–02 … 12 = 22–24。
SLOTS = [
    {"slot": 1, "key": "h01", "label": "00–02", "short": "00", "start": "00:00", "end": "02:00", "part": "night"},
    {"slot": 2, "key": "h02", "label": "02–04", "short": "02", "start": "02:00", "end": "04:00", "part": "night"},
    {"slot": 3, "key": "h03", "label": "04–06", "short": "04", "start": "04:00", "end": "06:00", "part": "night"},
    {"slot": 4, "key": "h04", "label": "06–08", "short": "06", "start": "06:00", "end": "08:00", "part": "dawn"},
    {"slot": 5, "key": "h05", "label": "08–10", "short": "08", "start": "08:00", "end": "10:00", "part": "dawn"},
    {"slot": 6, "key": "h06", "label": "10–12", "short": "10", "start": "10:00", "end": "12:00", "part": "day"},
    {"slot": 7, "key": "h07", "label": "12–14", "short": "12", "start": "12:00", "end": "14:00", "part": "day"},
    {"slot": 8, "key": "h08", "label": "14–16", "short": "14", "start": "14:00", "end": "16:00", "part": "day"},
    {"slot": 9, "key": "h09", "label": "16–18", "short": "16", "start": "16:00", "end": "18:00", "part": "dusk"},
    {"slot": 10, "key": "h10", "label": "18–20", "short": "18", "start": "18:00", "end": "20:00", "part": "dusk"},
    {"slot": 11, "key": "h11", "label": "20–22", "short": "20", "start": "20:00", "end": "22:00", "part": "dusk"},
    {"slot": 12, "key": "h12", "label": "22–24", "short": "22", "start": "22:00", "end": "24:00", "part": "night"},
]

# 时段段（用于背景色带；night 在一天中分两段出现：00–06 与 22–24）。
DAYPARTS = [
    {"id": "night", "name": "夜", "range": "22:00–06:00", "slots": [12, 1, 2, 3], "tone": "#0b1526"},
    {"id": "dawn", "name": "晨", "range": "06:00–10:00", "slots": [4, 5], "tone": "#102030"},
    {"id": "day", "name": "昼", "range": "10:00–16:00", "slots": [6, 7, 8], "tone": "#13263a"},
    {"id": "dusk", "name": "暮", "range": "16:00–22:00", "slots": [9, 10, 11], "tone": "#1b2038"},
]

# 虚构导则《栖川声景观测导则（2026 试行）》：昼间 06:00–22:00 限值 65 dB(A)，夜间 22:00–06:00 限值 55 dB(A)。
LIMITS = {
    "day": {"value": 65.0, "slots": [4, 5, 6, 7, 8, 9, 10, 11], "label": "昼间限值 65"},
    "night": {"value": 55.0, "slots": [12, 1, 2, 3], "label": "夜间限值 55"},
}

# 频段：低频 <250 Hz；中频 250 ≤ f < 2000 Hz；高频 ≥2000 Hz。
BANDS = [
    {"id": "low", "name": "低频", "range": "<250 Hz", "max": 250},
    {"id": "mid", "name": "中频", "range": "250–2000 Hz", "max": 2000},
    {"id": "high", "name": "高频", "range": "≥2000 Hz", "max": None},
]

# 每个站点 12 个时段：(LAeq dB(A), Lmax dB(A), 主导频率 Hz, 主导事件, 事件次数/10 分钟)。
# 全部为虚构合成值；LAeq/Lmax 保留 1 位小数，频率取 1/3 倍频程中心频率。
ROWS = {
    "s1": [
        (38.6, 41.8, 4000, "insects", 18),
        (36.4, 39.2, 6300, "insects", 24),
        (34.2, 36.4, 5000, "insects", 21),
        (46.8, 51.4, 3150, "birds", 16),
        (49.2, 54.2, 2500, "birds", 19),
        (45.6, 49.8, 1000, "wind", 9),
        (43.8, 47.4, 800, "wind", 7),
        (42.4, 46.0, 1250, "wind", 8),
        (47.6, 52.8, 2000, "birds", 14),
        (48.4, 53.6, 2500, "birds", 12),
        (44.2, 48.0, 4000, "insects", 13),
        (40.8, 44.6, 5000, "insects", 15),
    ],
    "s2": [
        (44.2, 48.0, 250, "water", 12),
        (42.6, 46.4, 200, "water", 10),
        (41.8, 45.4, 160, "water", 11),
        (52.4, 57.6, 3150, "birds", 15),
        (55.8, 61.0, 2500, "birds", 18),
        (53.2, 57.4, 630, "wind", 8),
        (52.6, 56.8, 800, "wind", 7),
        (54.8, 58.6, 1000, "construction", 10),
        (58.4, 62.8, 500, "voices", 17),
        (57.2, 61.4, 630, "voices", 20),
        (49.6, 53.8, 100, "traffic", 13),
        (46.4, 50.2, 125, "water", 9),
    ],
    "s3": [
        (46.8, 49.8, 4000, "insects", 8),
        (44.6, 47.6, 4000, "insects", 7),
        (43.2, 46.4, 5000, "insects", 6),
        (54.6, 58.2, 3150, "birds", 13),
        (58.2, 62.4, 800, "voices", 15),
        (57.4, 61.8, 160, "construction", 12),
        (60.8, 65.2, 1000, "voices", 11),
        (62.4, 66.8, 125, "traffic", 16),
        (66.2, 71.2, 630, "voices", 28),
        (63.8, 68.2, 250, "music", 21),
        (52.4, 56.6, 100, "traffic", 11),
        (48.6, 51.8, 4000, "insects", 5),
    ],
    "s4": [
        (48.4, 51.6, 3150, "insects", 6),
        (46.2, 49.4, 4000, "insects", 5),
        (45.8, 48.8, 4000, "insects", 5),
        (58.6, 63.0, 2500, "birds", 14),
        (62.4, 66.8, 800, "voices", 19),
        (60.2, 64.2, 200, "traffic", 15),
        (61.6, 65.8, 1000, "voices", 13),
        (63.2, 67.8, 160, "construction", 13),
        (64.8, 69.4, 630, "voices", 22),
        (61.4, 65.8, 500, "music", 18),
        (54.6, 58.8, 125, "traffic", 12),
        (50.8, 54.6, 3150, "insects", 5),
    ],
    "s5": [
        (50.2, 53.2, 4000, "insects", 5),
        (48.6, 51.4, 4000, "insects", 4),
        (49.4, 53.8, 100, "traffic", 9),
        (68.4, 74.2, 1000, "voices", 34),
        (71.6, 77.6, 800, "voices", 42),
        (66.8, 71.4, 630, "voices", 26),
        (63.4, 67.8, 125, "construction", 14),
        (61.8, 66.0, 800, "voices", 12),
        (59.6, 63.8, 160, "traffic", 17),
        (58.4, 62.6, 500, "music", 16),
        (53.2, 57.0, 630, "wind", 6),
        (51.6, 55.2, 3150, "insects", 4),
    ],
    "s6": [
        (52.8, 56.4, 160, "water", 8),
        (51.2, 55.0, 200, "water", 7),
        (50.6, 54.4, 125, "water", 8),
        (60.4, 64.6, 3150, "birds", 12),
        (63.8, 68.2, 800, "voices", 22),
        (64.6, 69.4, 200, "construction", 11),
        (66.2, 71.0, 630, "voices", 24),
        (67.4, 72.2, 160, "traffic", 21),
        (69.8, 74.6, 500, "voices", 31),
        (68.6, 73.0, 400, "music", 24),
        (56.4, 60.2, 250, "water", 9),
        (55.8, 59.4, 160, "water", 6),
    ],
    "s7": [
        (57.4, 61.2, 200, "water", 9),
        (56.2, 60.0, 160, "water", 8),
        (55.0, 58.6, 125, "water", 6),
        (61.8, 65.6, 1000, "voices", 16),
        (62.6, 66.4, 100, "traffic", 19),
        (63.4, 67.8, 125, "construction", 12),
        (65.0, 69.6, 500, "music", 14),
        (66.6, 70.8, 630, "music", 18),
        (70.4, 75.2, 800, "voices", 30),
        (72.6, 77.4, 400, "music", 27),
        (60.8, 64.6, 1250, "wind", 7),
        (58.4, 62.2, 160, "water", 7),
    ],
    "s8": [
        (60.4, 64.8, 80, "traffic", 24),
        (58.8, 63.2, 63, "traffic", 19),
        (57.6, 62.4, 80, "traffic", 17),
        (69.8, 74.6, 100, "traffic", 46),
        (72.6, 78.0, 80, "traffic", 58),
        (74.2, 88.7, 200, "construction", 11),
        (75.4, 80.2, 100, "traffic", 52),
        (72.4, 91.9, 160, "construction", 13),
        (71.2, 87.4, 160, "construction", 12),
        (76.8, 84.2, 80, "traffic", 64),
        (66.4, 71.8, 100, "traffic", 38),
        (62.8, 67.6, 80, "traffic", 27),
    ],
}


def half_up(x: float, nd: int = 1) -> float:
    """非负半入到 nd 位小数（避免 Python 银行家舍入；用整数微调规避二进制误差）。"""
    m = 10 ** nd
    return math.floor(x * m + 0.5 + 1e-9) / m


def build_rows() -> list[dict]:
    rows: list[dict] = []
    for site in SITES:
        for i, (laeq, lmax, freq, event, count) in enumerate(ROWS[site["id"]]):
            rows.append({
                "site": site["id"],
                "slot": i + 1,
                "laeq": round(laeq, 1),
                "lmax": round(lmax, 1),
                "freq": int(freq),
                "event": event,
                "count": int(count),
            })
    return rows


def band_of(freq: int) -> str:
    if freq < 250:
        return "low"
    if freq < 2000:
        return "mid"
    return "high"


def limit_of(slot: int) -> float:
    return 55.0 if slot in (12, 1, 2, 3) else 65.0


def derive(rows: list[dict]) -> list[dict]:
    """与 brief.md §4 一致的口径；供 --print 与自检使用（不写盘）。"""
    events = {e["id"]: e for e in EVENTS}
    sites = {s["id"]: s for s in SITES}
    slots = {s["slot"]: s for s in SLOTS}
    # 名次：LAeq 降序竞争排名（并列同名次、后续跳号）；同值按 site、slot 升序排表。
    ordered = sorted(rows, key=lambda r: (-r["laeq"], r["site"], r["slot"]))
    prev_val = None
    prev_rank = 0
    rank = {}
    for i, r in enumerate(ordered):
        if prev_val is not None and r["laeq"] == prev_val:
            rank[(r["site"], r["slot"])] = prev_rank
        else:
            rank[(r["site"], r["slot"])] = i + 1
            prev_val = r["laeq"]
            prev_rank = i + 1
    out = []
    for r in rows:
        key = (r["site"], r["slot"])
        lim = limit_of(r["slot"])
        out.append({
            **r,
            "key": f"{r['site']}-h{r['slot']:02d}",
            "siteName": sites[r["site"]]["name"],
            "eventName": events[r["event"]]["name"],
            "band": band_of(r["freq"]),
            "part": slots[r["slot"]]["part"],
            "delta": half_up(r["lmax"] - r["laeq"]),
            "limit": lim,
            "exceed": r["laeq"] > lim,
            "rank": rank[key],
        })
    return out


def aggregates(rows: list[dict]) -> dict:
    derived = derive(rows)
    by_site, by_slot = {}, {}
    for s in SITES:
        rs = [r for r in derived if r["site"] == s["id"]]
        by_site[s["id"]] = {
            "mean": half_up(sum(r["laeq"] for r in rs) / len(rs)),
            "max": max(r["laeq"] for r in rs),
            "min": min(r["laeq"] for r in rs),
            "exceed": sum(1 for r in rs if r["exceed"]),
            "nightMean": half_up(sum(r["laeq"] for r in rs if r["part"] == "night") / 4),
            "dayMean": half_up(sum(r["laeq"] for r in rs if r["part"] != "night") / 8),
        }
    for s in SLOTS:
        rs = [r for r in derived if r["slot"] == s["slot"]]
        by_slot[s["slot"]] = {
            "mean": half_up(sum(r["laeq"] for r in rs) / len(rs)),
            "exceed": sum(1 for r in rs if r["exceed"]),
        }
    night = [r for r in derived if r["part"] == "night"]
    day = [r for r in derived if r["part"] != "night"]
    event_counts = []
    for e in EVENTS:
        n = sum(1 for r in derived if r["event"] == e["id"])
        event_counts.append({"id": e["id"], "name": e["name"], "count": n})
    event_counts.sort(key=lambda x: (-x["count"], x["id"]))
    band_counts = []
    for b in BANDS:
        band_counts.append({"id": b["id"], "name": b["name"], "count": sum(1 for r in derived if r["band"] == b["id"])})
    loudest = max(derived, key=lambda r: (r["laeq"], r["site"], r["slot"]))
    quietest = min(derived, key=lambda r: (r["laeq"], r["site"], r["slot"]))
    peak = max(derived, key=lambda r: (r["lmax"], r["site"], r["slot"]))
    max_delta = max(derived, key=lambda r: (r["delta"], r["site"], r["slot"]))
    min_delta = min(derived, key=lambda r: (r["delta"], r["site"], r["slot"]))
    hi_freq = max(derived, key=lambda r: (r["freq"], r["site"], r["slot"]))
    lo_freq = min(derived, key=lambda r: (r["freq"], r["site"], r["slot"]))
    loud_site = max(SITES, key=lambda s: (by_site[s["id"]]["mean"], s["id"]))
    quiet_site = min(SITES, key=lambda s: (by_site[s["id"]]["mean"], s["id"]))
    loud_slot = max(SLOTS, key=lambda s: (by_slot[s["slot"]]["mean"], s["slot"]))
    quiet_slot = min(SLOTS, key=lambda s: (by_slot[s["slot"]]["mean"], s["slot"]))
    return {
        "bySite": by_site,
        "bySlot": by_slot,
        "total": len(derived),
        "mean": half_up(sum(r["laeq"] for r in derived) / len(derived)),
        "nightMean": half_up(sum(r["laeq"] for r in night) / len(night)),
        "dayMean": half_up(sum(r["laeq"] for r in day) / len(day)),
        "max": loudest["laeq"],
        "min": quietest["laeq"],
        "maxLmax": peak["lmax"],
        "maxDelta": max_delta["delta"],
        "minDelta": min_delta["delta"],
        "exceed": sum(1 for r in derived if r["exceed"]),
        "nightExceed": sum(1 for r in night if r["exceed"]),
        "dayExceed": sum(1 for r in day if r["exceed"]),
        "eventCounts": event_counts,
        "bandCounts": band_counts,
        "loudest": loudest,
        "quietest": quietest,
        "peak": peak,
        "maxDeltaRow": max_delta,
        "minDeltaRow": min_delta,
        "hiFreq": hi_freq,
        "loFreq": lo_freq,
        "loudSite": loud_site["id"],
        "quietSite": quiet_site["id"],
        "loudSlot": loud_slot["slot"],
        "quietSlot": quiet_slot["slot"],
    }


def build_meta() -> dict:
    return {
        "story": "听城 · 栖川夏至二十四小时声景志",
        "publisher": "栖川声景实验室 QICHUAN SOUNDSCAPE LAB（虚构）",
        "date": "2026-06-21",
        "range": "2026-06-21 00:00–24:00（夏至）",
        "unit": "dB(A)",
        "sample": "每时段 10 分钟采样窗",
        "sites": len(SITES),
        "events": len(EVENTS),
        "slots": len(SLOTS),
        "limits": {"day": 65.0, "night": 55.0, "daySlots": [4, 5, 6, 7, 8, 9, 10, 11], "nightSlots": [12, 1, 2, 3]},
        "bands": [{"id": b["id"], "name": b["name"], "range": b["range"]} for b in BANDS],
        "note": "全部站点、声景读数与事件均为虚构合成，仅用于出题与评测；不含任何真实录音、位置或个人信息。",
        "seed_note": SEED_NOTE,
    }


def csv_text(rows: list[dict]) -> str:
    lines = ["site,slot,laeq,lmax,freq,event,count"]
    for r in rows:
        lines.append(f"{r['site']},{r['slot']},{r['laeq']:.1f},{r['lmax']:.1f},{r['freq']},{r['event']},{r['count']}")
    return "\n".join(lines) + "\n"


def data_js_text(rows: list[dict]) -> str:
    payload = {
        "meta": build_meta(),
        "sites": SITES,
        "events": EVENTS,
        "slots": SLOTS,
        "dayparts": DAYPARTS,
        "limits": LIMITS,
        "bands": BANDS,
        "rows": rows,
    }
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    return (
        "// 由 input/generate.py 生成；请勿手改。\n"
        "// 原始字段：site / slot / laeq / lmax（dB(A)）/ freq（Hz）/ event / count；\n"
        "// 峰均差、频段、时段段、限值、超标、名次、站点/时段均值由 reference/engine.js 按 brief.md §4 推导。\n"
        "window.STORY_DATA = " + body + ";\n"
    )


def write_all() -> dict[str, str]:
    rows = build_rows()
    files = {
        "input/data/sites.json": json.dumps({"sites": SITES}, ensure_ascii=False, indent=2) + "\n",
        "input/data/events.json": json.dumps({"events": EVENTS}, ensure_ascii=False, indent=2) + "\n",
        "input/data/slots.json": json.dumps({"slots": SLOTS, "dayparts": DAYPARTS, "limits": LIMITS, "bands": BANDS}, ensure_ascii=False, indent=2) + "\n",
        "input/data/meta.json": json.dumps(build_meta(), ensure_ascii=False, indent=2) + "\n",
        "input/data/soundscape.csv": csv_text(rows),
        "reference/data.js": data_js_text(rows),
    }
    for rel, text in files.items():
        p = ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
    return files


def check_all() -> tuple[bool, list[str]]:
    rows = build_rows()
    expect = {
        "input/data/sites.json": json.dumps({"sites": SITES}, ensure_ascii=False, indent=2) + "\n",
        "input/data/events.json": json.dumps({"events": EVENTS}, ensure_ascii=False, indent=2) + "\n",
        "input/data/slots.json": json.dumps({"slots": SLOTS, "dayparts": DAYPARTS, "limits": LIMITS, "bands": BANDS}, ensure_ascii=False, indent=2) + "\n",
        "input/data/meta.json": json.dumps(build_meta(), ensure_ascii=False, indent=2) + "\n",
        "input/data/soundscape.csv": csv_text(rows),
        "reference/data.js": data_js_text(rows),
    }
    bad = []
    for rel, text in expect.items():
        p = ROOT / rel
        if not p.exists():
            bad.append(f"缺文件 {rel}")
            continue
        if p.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
            bad.append(f"内容不一致 {rel}")
    return (not bad), bad


def sanity(rows: list[dict]) -> list[str]:
    """自检：关键边界（并列、限值、频段、峰均差、事件计数）必须成立。"""
    problems = []
    if len(rows) != 96:
        problems.append(f"行数 {len(rows)} != 96")
    derived = derive(rows)
    keys = {(r["site"], r["slot"]) for r in rows}
    if len(keys) != 96:
        problems.append("站点×时段存在重复或缺失")
    ag = aggregates(rows)
    # 并列名次
    for (site, slot), expect_rank in [(("s7", 10), 4), (("s8", 5), 4), (("s6", 9), 10), (("s8", 4), 10), (("s2", 9), 44), (("s5", 10), 44), (("s7", 12), 44)]:
        r = next(x for x in derived if x["site"] == site and x["slot"] == slot)
        if r["rank"] != expect_rank:
            problems.append(f"{site} h{slot:02d} 期望并列第 {expect_rank}，实际 {r['rank']}")
    # 限值边界：严格大于才算超标
    for (site, slot), expect_exceed in [(("s7", 3), False), (("s7", 7), False), (("s6", 12), True), (("s5", 5), True)]:
        r = next(x for x in derived if x["site"] == site and x["slot"] == slot)
        if r["exceed"] != expect_exceed:
            problems.append(f"{site} h{slot:02d} 超标判定应为 {expect_exceed}")
    # 频段边界
    for (site, slot), expect_band in [(("s2", 1), "mid"), (("s3", 10), "mid"), (("s6", 11), "mid"), (("s1", 9), "high"), (("s8", 2), "low")]:
        r = next(x for x in derived if x["site"] == site and x["slot"] == slot)
        if r["band"] != expect_band:
            problems.append(f"{site} h{slot:02d} 频段应为 {expect_band}，实际 {r['band']}")
    # 聚合边界
    if ag["nightExceed"] != 8 or ag["dayExceed"] != 19 or ag["exceed"] != 27:
        problems.append(f"超标计数异常：夜 {ag['nightExceed']} 昼 {ag['dayExceed']} 总 {ag['exceed']}")
    if ag["max"] != 76.8 or ag["min"] != 34.2 or ag["maxLmax"] != 91.9:
        problems.append(f"极值异常：max={ag['max']} min={ag['min']} maxLmax={ag['maxLmax']}")
    if ag["maxDelta"] != 19.5 or ag["minDelta"] != 2.2:
        problems.append(f"峰均差异常：max={ag['maxDelta']} min={ag['minDelta']}")
    if ag["mean"] != 56.9 or ag["nightMean"] != 49.3 or ag["dayMean"] != 60.7:
        problems.append(f"均值异常：总 {ag['mean']} 夜 {ag['nightMean']} 昼 {ag['dayMean']}")
    if ag["loudSite"] != "s8" or ag["quietSite"] != "s1" or ag["loudSlot"] != 9 or ag["quietSlot"] != 3:
        problems.append(f"最值站点/时段异常：{ag['loudSite']} {ag['quietSite']} {ag['loudSlot']} {ag['quietSlot']}")
    # 事件计数与并列
    ec = {x["id"]: x["count"] for x in ag["eventCounts"]}
    if ec != {"traffic": 18, "voices": 17, "insects": 16, "water": 13, "birds": 9, "construction": 9, "music": 7, "wind": 7}:
        problems.append(f"事件计数异常：{ec}")
    # 站点均值与时段均值边界（四舍五入 .x5）
    if ag["bySite"]["s2"]["mean"] != 50.8:
        problems.append(f"江堤步道均值应为 50.8（50.75 半入），实际 {ag['bySite']['s2']['mean']}")
    if ag["bySlot"][1]["mean"] != 49.9:
        problems.append(f"00–02 时段均值应为 49.9（49.85 半入），实际 {ag['bySlot'][1]['mean']}")
    return problems


def print_summary(rows: list[dict]) -> None:
    derived = derive(rows)
    ag = aggregates(rows)
    print("站点 | 均值 | 夜均 | 昼均 | 超标 | 12 时段 LAeq")
    for s in SITES:
        rs = [r for r in derived if r["site"] == s["id"]]
        print(f"{s['id']} {s['name']} | {ag['bySite'][s['id']]['mean']:.1f} | {ag['bySite'][s['id']]['nightMean']:.1f} | "
              f"{ag['bySite'][s['id']]['dayMean']:.1f} | {ag['bySite'][s['id']]['exceed']} | "
              + ",".join(f"{r['laeq']:.1f}" for r in rs))
    print("\n时段 | 均值 | 超标")
    for s in SLOTS:
        print(f"h{s['slot']:02d} {s['label']} | {ag['bySlot'][s['slot']]['mean']:.1f} | {ag['bySlot'][s['slot']]['exceed']}")
    print(f"\n96 段均值 {ag['mean']:.1f} | 夜间均值 {ag['nightMean']:.1f} | 昼间均值 {ag['dayMean']:.1f}")
    print(f"最响 {ag['max']:.1f}（{ag['loudest']['siteName']} {ag['loudest']['slot']}）| 最静 {ag['min']:.1f}（{ag['quietest']['siteName']} {ag['quietest']['slot']}）")
    print(f"峰值最高 {ag['maxLmax']:.1f}（{ag['peak']['siteName']} {ag['peak']['slot']}）| 最大峰均差 {ag['maxDelta']:.1f} | 最小 {ag['minDelta']:.1f}")
    print(f"超标 {ag['exceed']}（夜 {ag['nightExceed']} / 昼 {ag['dayExceed']}）")
    print("事件:", " ".join(f"{x['name']}={x['count']}" for x in ag["eventCounts"]))
    print("频段:", " ".join(f"{x['name']}={x['count']}" for x in ag["bandCounts"]))
    print("\n并列名次（前 12）:")
    for r in sorted(derived, key=lambda r: (r["rank"], r["site"], r["slot"]))[:16]:
        print(f"  #{r['rank']:>2} {r['laeq']:.1f} {r['siteName']} {r['slot']:>2} {r['eventName']} Δ{r['delta']:.1f} {r['band']}")
    print("\nsha256 of soundscape.csv:", hashlib.sha256(csv_text(rows).encode()).hexdigest())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--print", action="store_true")
    args = ap.parse_args()
    rows = build_rows()
    problems = sanity(rows)
    if args.check:
        ok, bad = check_all()
        if problems:
            print("数据自检失败：")
            for p in problems:
                print("  -", p)
            return 1
        if not ok:
            print("文件与生成器不一致：")
            for b in bad:
                print("  -", b)
            return 1
        print(f"OK: input/data/* 与 reference/data.js 均与生成器一致（{len(check_all()[1]) or 6} 个文件）")
        return 0
    if problems:
        print("数据自检失败：")
        for p in problems:
            print("  -", p)
        return 1
    files = write_all()
    print(f"[ok] 已写入 {len(files)} 个文件：" + "、".join(files))
    if args.print:
        print()
        print_summary(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
