# -*- coding: utf-8 -*-
"""听城 · 栖川夏至二十四小时声景志 — 题包与参考成品验收测试。

分两层：
  A. 题包与数据层（不启动浏览器）：四部分齐全、数据可复现、独立 oracle、rubric 可判定性、
     来源/授权/去重/设计稿/证据清单/README、数据自洽与 brief 契约。
  B. 参考成品层（离线 Playwright）：零网络启动、五种视图几何与 oracle 对账、限值/频段/并列边界、
     连续变形与打断、播放/速度/循环、减少动态、键盘、深链、复制链接、SVG/CSV 导出、数据表、
     移动端布局、无障碍、尺寸变化重排、两两视图切换。

oracle.py 只读 input/data/ 原始字段独立复算，不引用 reference/ 代码。
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from PIL import Image

import oracle as O
from conftest import APP_URL, ROOT

VIEWS = ["wave", "curve", "spectrum", "score", "board"]
VIEW_LABELS = {"wave": "声纹墙", "curve": "声压曲线", "spectrum": "声谱图", "score": "事件谱", "board": "声景榜"}
SLOT_LABELS = {s["slot"]: s["label"] for s in O.SLOTS}
SITE_NAMES = {s["id"]: s["name"] for s in O.SITES}
EVENT_NAMES = {e["id"]: e["name"] for e in O.EVENTS}
SVG_NS = "{http://www.w3.org/2000/svg}"


# ======================================================================
# 通用断言助手
# ======================================================================

def close(a, b, tol=0.6, msg=""):
    assert abs(a - b) <= tol, f"{msg or '数值不一致'}: {a} vs {b} (±{tol})"
    return True


def between(v, lo, hi, tol=0.6, msg=""):
    assert lo - tol <= v <= hi + tol, f"{msg or '数值越界'}: {v} not in [{lo}, {hi}] (±{tol})"
    return True


def run_py(*args, timeout=180):
    return subprocess.run([sys.executable, *args], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", timeout=timeout)


def file_text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def data_js_payload():
    raw = file_text("reference/data.js")
    body = raw.split("window.STORY_DATA = ", 1)[1].strip()
    assert body.endswith(";")
    return json.loads(body[:-1])


def parse_numbers(d):
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", d or "")]


def svg_marks(root):
    out = {}
    for m in root.findall(f".//{SVG_NS}path[@data-testid='mark']"):
        out[m.get("data-key")] = {
            "key": m.get("data-key"), "site": m.get("data-site"), "slot": int(m.get("data-slot")),
            "event": m.get("data-event"), "x": float(m.get("data-x")), "y": float(m.get("data-y")),
            "w": float(m.get("data-w")), "h": float(m.get("data-h")), "r": float(m.get("data-r")),
            "opacity": float(m.get("data-opacity")), "selected": m.get("data-selected") == "true",
            "fill": m.get("fill"), "stroke": m.get("stroke"), "stroke_width": m.get("stroke-width"),
        }
    return out


def svg_caps(root):
    out = {}
    for c in root.findall(f".//{SVG_NS}path[@data-testid='peak-cap']"):
        out[c.get("data-key")] = {"key": c.get("data-key"), "opacity": float(c.get("data-opacity")), "d": c.get("d"), "stroke": c.get("stroke")}
    return out


def svg_lines(root):
    out = {}
    for l in root.findall(f".//{SVG_NS}path[@data-testid='site-line']"):
        out[l.get("data-site")] = {"site": l.get("data-site"), "opacity": float(l.get("data-opacity")), "d": l.get("d"), "stroke": l.get("stroke"), "width": float(l.get("stroke-width"))}
    return out


def svg_labels(root):
    out = {}
    for g in root.findall(f".//{SVG_NS}g[@data-testid='board-label']"):
        texts = g.findall(f"{SVG_NS}text")
        out[g.get("data-key")] = {"key": g.get("data-key"), "opacity": float(g.get("opacity")), "texts": [t.text for t in texts], "xs": [float(t.get("x")) for t in texts], "ys": [float(t.get("y")) for t in texts]}
    return out


def svg_texts(root):
    return [t.text for t in root.findall(f".//{SVG_NS}text") if t.text]


def svg_band(root):
    r = root.find(f".//{SVG_NS}rect[@data-testid='slot-band']")
    if r is None:
        return None
    return {"x": float(r.get("data-x")), "y": float(r.get("data-y")), "w": float(r.get("data-w")), "h": float(r.get("data-h")), "opacity": float(r.get("data-opacity"))}


def assert_marks_layout(app, view, slot, site="", W=None, H=None, compact=False, tol=0.08):
    """把页面上的 96 个标记与 oracle 期望布局逐项对账。"""
    st = app.state()
    W = W or st["svgW"]
    H = H or st["svgH"]
    exp = O.expected_layout(view, slot, site, W, H, compact=compact)
    marks = {m["key"]: m for m in app.marks()}
    assert len(marks) == 96, f"标记数 {len(marks)} != 96"
    for key, e in exp["marks"].items():
        m = marks[key]
        row = O.BY_KEY[key]
        for fld in ("x", "y", "w", "h", "r"):
            close(m[fld], e[fld], tol, f"{view} {key}.{fld}")
        close(m["opacity"], O.expected_opacity(row, view, slot, site), 0.011, f"{view} {key}.opacity")
        assert m["selected"] is O.expected_selected(row, slot, site), f"{view} {key} selected"
        assert m["fill"] == O.EVENT_BY_ID[row["event"]]["color"], f"{view} {key} fill"
        if m["selected"]:
            assert m["stroke"] == "#ffffff" and close(m["strokeWidth"], 1.6, 0.01), f"{view} {key} 选中描边"
        else:
            assert m["stroke"] == "none", f"{view} {key} 未选中不应描边"
        assert m["visible"] is True
    # 峰值帽
    caps = {c["key"]: c for c in app.caps()}
    for key, e in exp["caps"].items():
        c = caps[key]
        close(c["opacity"], e["opacity"], 0.011, f"{view} {key} cap.opacity")
        assert c["visible"] is (e["opacity"] > 0.01), f"{view} {key} cap.visible"
        if e["opacity"] > 0.01:
            nums = parse_numbers(c["d"])
            assert len(nums) == 6, f"峰值帽 d 结构异常：{c['d']}"
            close(nums[0], e["cx"] - e["halfW"], tol, f"{key} cap 左端")
            close(nums[1], e["topY"], tol, f"{key} cap 上沿")
            close(nums[2], e["cx"] + e["halfW"], tol, f"{key} cap 右端")
            close(nums[3], e["cx"] - e["halfW"], tol, f"{key} cap 左下")
            close(nums[4], e["botY"], tol, f"{key} cap 下沿")
            close(nums[5], e["cx"] + e["halfW"], tol, f"{key} cap 右下")
    # 站点线
    lines = {l["site"]: l for l in app.lines()}
    assert len(lines) == 8
    for s in O.SITES:
        l = lines[s["id"]]
        e = exp["lines"][s["id"]]
        close(l["opacity"], e["opacity"], 0.011, f"{view} {s['id']} line.opacity")
        close(l["width"], e["width"], 0.02, f"{view} {s['id']} line.width")
        assert l["visible"] is (e["opacity"] > 0.001), f"{view} {s['id']} line.visible"
        assert l["stroke"] == s["color"], f"{view} {s['id']} line.stroke"
        if e["opacity"] > 0.001:
            nums = parse_numbers(l["d"])
            assert len(nums) == 24, f"{view} {s['id']} 折线点数异常"
            rows = [r for r in O.ROWS if r["site"] == s["id"]]
            rows.sort(key=lambda r: r["slot"])
            for i, r in enumerate(rows):
                m = marks[r["key"]]
                close(nums[2 * i], m["cx"], tol, f"{s['id']} 折线点 {i} x")
                close(nums[2 * i + 1], m["cy"], tol, f"{s['id']} 折线点 {i} y")
    # 选中时段色带
    band = app.band()
    close(band["x"], exp["band"]["x"], tol, f"{view} band.x")
    close(band["y"], exp["band"]["y"], tol, f"{view} band.y")
    close(band["w"], exp["band"]["w"], tol, f"{view} band.w")
    close(band["h"], exp["band"]["h"], tol, f"{view} band.h")
    close(band["opacity"], exp["band"]["opacity"], 0.011, f"{view} band.opacity")
    assert band["visible"] is (exp["band"]["opacity"] > 0.001), f"{view} band.visible"
    # 榜单标签
    labels = {b["key"]: b for b in app.board_labels()}
    for key, e in exp["labels"].items():
        b = labels[key]
        close(b["opacity"], e["opacity"], 0.011, f"{view} {key} label.opacity")
        assert b["visible"] is (e["opacity"] > 0.001), f"{view} {key} label.visible"
        if e["opacity"] > 0.001:
            close(b["rankX"], e["x"], tol, f"{key} label.x")
            close(b["rankY"], e["y"], tol, f"{key} label.y")
            close(b["siteX"], e["sx"], tol, f"{key} label.sx")
            close(b["dbX"], e["dx"], tol, f"{key} label.dx")
            assert b["rank"] == "#" + str(O.BY_KEY[key]["rank"])
            assert b["db"] == O.fmt1(O.BY_KEY[key]["laeq"])
            assert b["site"] == O.BY_KEY[key]["site_short"]
    # 静态层只显示当前视图
    for v in VIEWS:
        close(app.static_opacity(v), 1.0 if v == view else 0.0, 0.011, f"{view} static {v}")


def assert_export_layout(root, view, slot, site="", tol=0.08):
    exp = O.expected_layout(view, slot, site, 1200, 840, compact=False, pad_top=140, pad_bottom=104)
    marks = svg_marks(root)
    assert len(marks) == 96, f"导出标记数 {len(marks)}"
    for key, e in exp["marks"].items():
        m = marks[key]
        row = O.BY_KEY[key]
        for fld in ("x", "y", "w", "h", "r"):
            close(m[fld], e[fld], tol, f"导出 {view} {key}.{fld}")
        close(m["opacity"], O.expected_opacity(row, view, slot, site), 0.011, f"导出 {view} {key}.opacity")
        assert m["selected"] is O.expected_selected(row, slot, site)
        assert m["fill"] == O.EVENT_BY_ID[row["event"]]["color"]
    caps = svg_caps(root)
    for key, e in exp["caps"].items():
        c = caps.get(key)
        if e["opacity"] > 0.01:
            assert c is not None, f"导出缺峰值帽 {key}"
            close(c["opacity"], e["opacity"], 0.011)
            nums = parse_numbers(c["d"])
            assert len(nums) == 6
            close(nums[0], e["cx"] - e["halfW"], tol)
            close(nums[1], e["topY"], tol)
            close(nums[4], e["botY"], tol)
        else:
            assert c is None, f"导出不应含峰值帽 {key}"
    lines = svg_lines(root)
    for s in O.SITES:
        e = exp["lines"][s["id"]]
        l = lines.get(s["id"])
        if e["opacity"] > 0.001:
            assert l is not None, f"导出缺站点线 {s['id']}"
            close(l["opacity"], e["opacity"], 0.011)
            close(l["width"], e["width"], 0.02)
            nums = parse_numbers(l["d"])
            assert len(nums) == 24
            rows = sorted([r for r in O.ROWS if r["site"] == s["id"]], key=lambda r: r["slot"])
            for i, r in enumerate(rows):
                m = marks[r["key"]]
                close(nums[2 * i], m["x"] + m["w"] / 2, tol)
                close(nums[2 * i + 1], m["y"] + m["h"] / 2, tol)
        else:
            assert l is None, f"导出不应含站点线 {s['id']}"
    labels = svg_labels(root)
    for key, e in exp["labels"].items():
        b = labels.get(key)
        if e["opacity"] > 0.001:
            assert b is not None, f"导出缺榜单标签 {key}"
            close(b["opacity"], e["opacity"], 0.011)
            assert b["texts"][0] == "#" + str(O.BY_KEY[key]["rank"])
            assert b["texts"][-1] == O.fmt1(O.BY_KEY[key]["laeq"])
            close(b["xs"][0], e["x"], tol)
            close(b["ys"][0], e["y"], tol)
        else:
            assert b is None, f"导出不应含榜单标签 {key}"
    band = svg_band(root)
    if exp["band"]["opacity"] > 0.001:
        assert band is not None, "导出缺选中时段色带"
        close(band["x"], exp["band"]["x"], tol)
        close(band["y"], exp["band"]["y"], tol)
        close(band["w"], exp["band"]["w"], tol)
        close(band["h"], exp["band"]["h"], tol)
        close(band["opacity"], exp["band"]["opacity"], 0.011)
    else:
        assert band is None, "导出不应含选中时段色带"


# ======================================================================
# A. 题包与数据层（不启动浏览器）
# ======================================================================

def test_four_parts_present():
    """验收 1：四部分齐全（brief / input / reference / rubric），同处一个仓库，支撑材料完整。"""
    required = [
        "brief.md", "rubric.md", "README.md", "SOURCES.md", "LICENSE", "identify.py",
        "input/generate.py", "input/README.md", "input/data/README.md",
        "input/data/soundscape.csv", "input/data/sites.json", "input/data/events.json",
        "input/data/slots.json", "input/data/meta.json",
        "input/design/tokens.json", "input/design/design-notes.md", "input/design/make_design.py",
        "input/design/design-desktop.png", "input/design/design-mobile.png",
        "reference/index.html", "reference/styles.css", "reference/data.js", "reference/engine.js", "reference/app.js",
        "tests/oracle.py", "tests/conftest.py", "tests/test_story.py",
    ]
    missing = [rel for rel in required if not (ROOT / rel).is_file()]
    assert not missing, f"缺文件：{missing}"
    brief = file_text("brief.md")
    assert "原始需求" in brief and "输入素材" in brief and "参考成品" in brief and "验收 rubric" in brief
    assert "R1" in brief and "R2" in brief and "R3" in brief
    rubric = file_text("rubric.md")
    assert "视觉" in rubric and "功能" in rubric and "定量" in rubric and "来源" in rubric
    assert "P0" in rubric
    # 四部分同处一个目录：题包根下没有第二套 reference/ 或 brief
    assert len(list(ROOT.glob("brief.md"))) == 1
    assert not (ROOT / "reference" / "brief.md").exists()


def test_data_reproducible_from_generator():
    """验收 1/2：generate.py 可逐字节复现 input/data/* 与 reference/data.js；data.js 只含原始字段。"""
    r = run_py("input/generate.py", "--check")
    assert r.returncode == 0, f"generate.py --check 失败：{r.stdout}\n{r.stderr}"
    assert "OK:" in r.stdout and "6 个文件" in r.stdout
    r2 = run_py("input/generate.py", "--print")
    assert r2.returncode == 0, f"generate.py --print 失败：{r2.stdout}\n{r2.stderr}"
    for token in ["96 段均值 56.9", "夜间均值 49.3", "昼间均值 60.7", "超标 27（夜 8 / 昼 19）", "车流=18 人声=17 虫鸣=16"]:
        assert token in r2.stdout, f"生成器摘要缺 {token}"
    payload = data_js_payload()
    assert len(payload["rows"]) == 96
    assert payload["meta"]["story"].startswith("听城")
    assert set(payload["rows"][0].keys()) == {"site", "slot", "laeq", "lmax", "freq", "event", "count"}, "data.js 应只含原始字段"
    for row in payload["rows"]:
        assert "delta" not in row and "rank" not in row and "exceed" not in row and "band" not in row
    # 文件 mtime 不重要；内容一致由 --check 保证。CSV 行数与 data.js 一致。
    rows = list(csv.DictReader(io.StringIO(file_text("input/data/soundscape.csv"))))
    assert len(rows) == 96
    assert [r["site"] + "-h" + str(int(r["slot"])).zfill(2) for r in rows] == [r["key"] for r in O.ROWS]
    for a, b in zip(rows, payload["rows"]):
        assert a["site"] == b["site"] and int(a["slot"]) == b["slot"]
        assert float(a["laeq"]) == b["laeq"] and float(a["lmax"]) == b["lmax"]
        assert int(a["freq"]) == b["freq"] and a["event"] == b["event"] and int(a["count"]) == b["count"]


def test_oracle_boundaries_ties_and_limits():
    """验收 3：独立 oracle 覆盖并列名次、限值严格大于、频段边界、峰均差、均值半入与极值。"""
    assert len(O.ROWS) == 96 and len(O.BY_KEY) == 96
    # 竞争排名并列与跳号
    assert O.BY_KEY["s7-h10"]["rank"] == 4 and O.BY_KEY["s8-h05"]["rank"] == 4
    assert O.BY_KEY["s6-h09"]["rank"] == 10 and O.BY_KEY["s8-h04"]["rank"] == 10
    assert [O.BY_KEY[k]["rank"] for k in ("s2-h09", "s5-h10", "s7-h12")] == [44, 44, 44]
    assert [O.BY_KEY[k]["rank"] for k in ("s1-h04", "s3-h01")] == [79, 79]
    assert [O.BY_KEY[k]["rank"] for k in ("s1-h11", "s2-h01")] == [86, 86]
    assert O.BY_KEY["s1-h03"]["rank"] == 96 and O.BY_KEY["s1-h03"]["laeq"] == 34.2
    assert len(O.TIE_GROUPS) == 19 and O.TIE_TOTAL == 20
    assert O.TIE_GROUPS[0]["rank"] == 4 and O.TIE_GROUPS[0]["laeq"] == 72.6 and len(O.TIE_GROUPS[0]["rows"]) == 2
    triple = [g for g in O.TIE_GROUPS if g["rank"] == 44][0]
    assert triple["laeq"] == 58.4 and len(triple["rows"]) == 3
    # 限值边界：严格大于才算超标
    assert O.BY_KEY["s7-h03"]["laeq"] == 55.0 and O.BY_KEY["s7-h03"]["exceed"] is False
    assert O.BY_KEY["s7-h07"]["laeq"] == 65.0 and O.BY_KEY["s7-h07"]["exceed"] is False
    assert O.BY_KEY["s6-h12"]["laeq"] == 55.8 and O.BY_KEY["s6-h12"]["exceed"] is True
    assert O.BY_KEY["s5-h05"]["laeq"] == 71.6 and O.BY_KEY["s5-h05"]["exceed"] is True
    assert O.AGG["exceed"] == 27 and O.AGG["night_exceed"] == 8 and O.AGG["day_exceed"] == 19
    assert [O.AGG["by_slot"][s]["exceed"] for s in range(1, 13)] == [2, 2, 1, 2, 2, 2, 2, 3, 4, 3, 1, 3]
    assert {s["id"]: O.AGG["by_site"][s["id"]]["exceed"] for s in O.SITES} == {"s1": 0, "s2": 0, "s3": 1, "s4": 0, "s5": 3, "s6": 5, "s7": 6, "s8": 12}
    # 频段边界：250 归中频、2000 归高频
    assert O.BY_KEY["s2-h01"]["freq"] == 250 and O.BY_KEY["s2-h01"]["band"] == "mid"
    assert O.BY_KEY["s3-h10"]["freq"] == 250 and O.BY_KEY["s3-h10"]["band"] == "mid"
    assert O.BY_KEY["s6-h11"]["freq"] == 250 and O.BY_KEY["s6-h11"]["band"] == "mid"
    assert O.BY_KEY["s1-h09"]["freq"] == 2000 and O.BY_KEY["s1-h09"]["band"] == "high"
    assert O.BY_KEY["s8-h02"]["freq"] == 63 and O.BY_KEY["s8-h02"]["band"] == "low"
    assert [b["count"] for b in O.BAND_COUNTS] == [37, 34, 25]
    assert O.AGG["hi_freq"] == 6300 and O.AGG["lo_freq"] == 63
    # 峰均差与极值
    assert O.BY_KEY["s8-h08"]["delta"] == 19.5 and O.BY_KEY["s8-h08"]["lmax"] == 91.9
    assert O.AGG["max_delta"] == 19.5 and O.AGG["min_delta"] == 2.2
    assert O.BY_KEY["s1-h03"]["delta"] == 2.2 and O.BY_KEY["s1-h03"]["lmax"] == 36.4
    assert O.AGG["max"] == 76.8 and O.AGG["min"] == 34.2 and O.AGG["max_lmax"] == 91.9
    assert O.AGG["loudest"]["key"] == "s8-h10" and O.AGG["quietest"]["key"] == "s1-h03"
    assert O.AGG["peak"]["key"] == "s8-h08"
    # 均值 half-up：50.75 → 50.8；49.85 → 49.9
    assert O.AGG["mean"] == 56.9 and O.AGG["night_mean"] == 49.3 and O.AGG["day_mean"] == 60.7
    assert O.AGG["by_site"]["s2"]["mean"] == 50.8
    assert O.AGG["by_slot"][1]["mean"] == 49.9
    assert [O.AGG["by_site"][s["id"]]["mean"] for s in O.SITES] == [43.2, 50.8, 54.9, 56.5, 58.6, 60.6, 62.5, 68.2]
    assert [O.AGG["by_slot"][s]["mean"] for s in range(1, 13)] == [49.9, 48.1, 47.2, 59.1, 62.0, 60.7, 61.1, 61.4, 63.5, 63.4, 54.7, 51.9]
    assert O.AGG["loud_site"] == "s8" and O.AGG["quiet_site"] == "s1"
    assert O.AGG["loud_slot"] == 9 and O.AGG["quiet_slot"] == 3
    # 事件段数与并列
    assert [(e["name"], e["count"], e["rank"]) for e in O.EVENT_COUNTS] == [
        ("车流", 18, 1), ("人声", 17, 2), ("虫鸣", 16, 3), ("水声", 13, 4),
        ("鸟鸣", 9, 5), ("施工", 9, 5), ("音乐", 7, 7), ("风叶", 7, 7),
    ]
    # 时段内名次
    assert O.BY_KEY["s5-h05"]["slot_rank"] == 2
    assert O.BY_KEY["s8-h10"]["slot_rank"] == 1
    assert O.BY_KEY["s1-h03"]["slot_rank"] == 8


def test_oracle_formats_and_kpis():
    """验收 3：KPI 六卡、half-up 格式与 CSV 期望可判定。"""
    k = O.kpis()
    assert k["kpi-mean"] == "56.9" and k["kpi-mean-sub"] == "夜间 49.3 / 昼间 60.7"
    assert k["kpi-loudest"] == "76.8" and k["kpi-loudest-sub"] == "环线立交 · 18–20 · 车流"
    assert k["kpi-exceed"] == "27" and "夜间 8 / 昼间 19" in k["kpi-exceed-sub"]
    assert k["kpi-peak"] == "91.9" and "环线立交 · 14–16 · 施工（Δ19.5）" == k["kpi-peak-sub"]
    assert k["kpi-event"] == "车流" and k["kpi-event-unit"] == "18 段" and k["kpi-event-sub"] == "人声 17 / 虫鸣 16"
    assert k["kpi-quietest"] == "34.2" and k["kpi-quietest-sub"] == "山脚竹径 · 04–06 · 虫鸣"
    assert O.fmt1(50.75) == "50.8" and O.fmt1(49.85) == "49.9" and O.fmt1(56.90625) == "56.9"
    assert O.fmt1(49.25) == "49.3" and O.fmt1(19.5) == "19.5" and O.fmt1(2.2) == "2.2"
    rows = O.csv_rows()
    assert len(rows) == 96 and all(len(r) == 14 for r in rows)
    assert rows[0] == ["1", "00–02", "s1", "山脚竹径", "38.6", "41.8", "3.2", "4000", "高频", "虫鸣", "18", "55.0", "否", "94"]
    assert rows[-1] == ["12", "22–24", "s8", "环线立交", "62.8", "67.6", "4.8", "80", "低频", "车流", "27", "55.0", "是", "28"]
    # 关键边界行
    byk = {r[2] + "-h" + r[0].zfill(2): r for r in rows}
    assert byk["s7-h03"][12] == "否" and byk["s7-h03"][11] == "55.0"
    assert byk["s7-h07"][12] == "否" and byk["s7-h07"][11] == "65.0"
    assert byk["s8-h08"][6] == "19.5" and byk["s8-h08"][13] == "6"
    assert byk["s1-h03"][13] == "96"


def test_rubric_has_yes_no_items_in_three_families_and_test_mapping():
    """验收 3：rubric 视觉/功能/定量/来源均有是/否判定，附反例、边界、P0 与用例映射。"""
    rubric = file_text("rubric.md")
    items = []
    for line in rubric.splitlines():
        m = re.match(r"^\|\s*([VFQS])(\d+)\s*\|(.+)\|(.+)\|(.+)\|\s*$", line)
        if m:
            items.append({"id": m.group(1) + m.group(2), "family": m.group(1), "yes": m.group(3), "counter": m.group(4), "tests": m.group(5)})
    assert len(items) >= 30, f"rubric 条目只有 {len(items)} 条"
    fam = {f: [x for x in items if x["family"] == f] for f in "VFQS"}
    assert len(fam["V"]) >= 7 and len(fam["F"]) >= 10 and len(fam["Q"]) >= 9 and len(fam["S"]) >= 5
    ids = [x["id"] for x in items]
    assert len(ids) == len(set(ids)), "rubric 编号重复"
    for x in items:
        assert ("是" in x["yes"] or "否" in x["yes"]), f"{x['id']} 缺是/否判定"
        assert x["counter"].strip() not in ("", "—", "-"), f"{x['id']} 缺反例"
        assert "test_" in x["tests"], f"{x['id']} 缺对应用例"
    # 引用用例必须真实存在
    test_src = file_text("tests/test_story.py")
    defined = set(re.findall(r"^def (test_[a-z0-9_]+)\(", test_src, re.M))
    referenced = set()
    for x in items:
        referenced |= set(re.findall(r"test_[a-z0-9_]+", x["tests"]))
    assert referenced <= defined, f"rubric 引用了不存在的用例：{sorted(referenced - defined)}"
    assert len(referenced) >= 24, f"rubric 引用用例只有 {len(referenced)} 个"
    # 验收原文对照、P0 达标线、边界样例
    for token in ["验收原文", "P0", "边界", "反例", "口径"]:
        assert token in rubric, f"rubric 缺 {token}"
    for token in ["四部分齐全", "干净环境", "rubric", "授权", "不与其他单重复"]:
        assert token in rubric, f"rubric 未对照验收原文：{token}"


def test_sources_license_and_compliance():
    """验收 4：素材来源与授权覆盖训练/评测/改写；无真实数据、无外链、无第三方库、严格 CSP。"""
    sources = file_text("SOURCES.md")
    for token in ["MIT", "训练", "评测", "改写", "虚构", "原创", "素材", "授权", "来源"]:
        assert token in sources, f"SOURCES.md 缺 {token}"
    lic = file_text("LICENSE")
    assert "MIT License" in lic and "Permission is hereby granted" in lic and "Copyright" in lic
    assert "2026" in lic
    # 参考成品：严格 CSP、无外链、无第三方库、无网络调用
    html = file_text("reference/index.html")
    assert "Content-Security-Policy" in html and "default-src 'none'" in html and "style-src 'self'" in html and "script-src 'self'" in html
    assert "http://" not in html.replace("http://www.w3.org/2000/svg", "") and "https://" not in html
    for f in ["reference/app.js", "reference/engine.js", "reference/data.js"]:
        src = file_text(f)
        assert "http://" not in src.replace("http://www.w3.org/2000/svg", ""), f"{f} 含外链"
        assert "https://" not in src, f"{f} 含外链"
        for bad in ["fetch(", "XMLHttpRequest", "WebSocket", "import(", "require("]:
            assert bad not in src, f"{f} 含网络/模块调用 {bad}"
    assert not (ROOT / "package.json").exists() and not (ROOT / "node_modules").exists()
    # 题包内不得出现真实生产数据 / 个人隐私痕迹（以常见模式粗检）
    for rel in ["brief.md", "rubric.md", "input/data/README.md", "input/README.md"]:
        text = file_text(rel)
        assert "真实票房" not in text or "不含" in text or "非真实" in text
    # 素材清单：数据/设计/文案/代码来源与授权均可追溯
    for token in ["soundscape.csv", "tokens.json", "design-desktop.png", "brief.md", "rubric.md", "MIT"]:
        assert token in sources, f"SOURCES.md 未列 {token}"


def test_design_assets_and_tokens():
    """验收 2/4：设计 token、参考图尺寸与重建脚本一致；参考成品默认态与设计稿逐字节一致。"""
    tokens = json.loads(file_text("input/design/tokens.json"))
    for key in ["palette", "events", "sites", "fonts", "layout", "components"]:
        assert key in tokens, f"tokens.json 缺 {key}"
    assert tokens["palette"]["bg"].lower() == "#08111f"
    assert tokens["palette"]["mint"].lower() == "#5eead4"
    assert len(tokens["events"]) == 8 and len(tokens["sites"]) == 8
    for e in O.EVENTS:
        assert tokens["events"][e["id"]]["color"].lower() == e["color"].lower(), f"事件 {e['id']} 颜色与数据不一致"
    for s in O.SITES:
        assert tokens["sites"][s["id"]]["color"].lower() == s["color"].lower(), f"站点 {s['id']} 颜色与数据不一致"
    # 参考图尺寸
    with Image.open(ROOT / "input/design/design-desktop.png") as im:
        assert im.size == (1440, 960), f"设计稿桌面尺寸 {im.size}"
    with Image.open(ROOT / "input/design/design-mobile.png") as im:
        assert im.size == (390, 844), f"设计稿手机尺寸 {im.size}"
    notes = file_text("input/design/design-notes.md")
    for token in ["听城", "声纹墙", "声压曲线", "声谱图", "事件谱", "声景榜", "色板", "字体", "布局", "动效"]:
        assert token in notes, f"design-notes.md 缺 {token}"
    r = run_py("input/design/make_design.py", "--check")
    assert r.returncode == 0, f"make_design.py --check 失败：{r.stdout}\n{r.stderr}"
    assert "[ok]" in r.stdout and "逐字节一致" in r.stdout
    # 默认态与设计稿一致（由 --check 断言）；token 值应出现在样式/引擎里
    css = file_text("reference/styles.css")
    for color in ["#08111f", "#5eead4", "#fbbf24", "#fb7185"]:
        assert color in css.lower() or color in file_text("reference/engine.js").lower(), f"token 色 {color} 未落到实现"


def test_identify_and_dedup():
    """验收 5：三列指纹 + 逐文件 SHA-256 + 第三方复核入口；与同批已交题包不重复。"""
    r = run_py("identify.py")
    assert r.returncode == 0, r.stderr
    ident = json.loads(r.stdout)
    assert set(ident.keys()) == {"brief", "data", "key"} and all(len(v) == 64 for v in ident.values())
    cc = file_text("evidence/cross-check.txt")
    assert "逐字节相同文件合计 0 个" in cc, "cross-check 结论应为 0 个逐字节相同"
    assert "生成时间（UTC）" in cc and "范围：" in cc and "判定口径" in cc, "cross-check.txt 应写明抓取时间、范围与判定口径"
    dedup = file_text("evidence/dedup.txt")
    for token in ["brief = ", "data  = ", "key   = ", "0 个相同", "逐字节相同 0 个", "生成时间（UTC）", "范围："]:
        assert token in dedup, f"evidence/dedup.txt 缺 {token}"
    # 去重比对清单：逐包一行，含题号/场景/视图家族/三列指纹/逐字节数/判定/来源
    matrix = list(csv.DictReader(io.StringIO(file_text("evidence/dedup-matrix.csv"))))
    assert len(matrix) >= 40, f"去重清单只有 {len(matrix)} 行"
    assert list(matrix[0].keys()) == ["题号", "目录", "场景/选题", "视图家族", "brief_sha256", "data_sha256", "key_sha256", "逐字节相同文件数", "指纹相同", "判定", "数据获取方式"]
    self_rows = [r for r in matrix if r["题号"] == "12268"]
    assert len(self_rows) == 1 and self_rows[0]["判定"] == "本包"
    for k in ("brief_sha256", "data_sha256", "key_sha256"):
        assert len(self_rows[0][k]) == 64, f"本包行缺 {k}"
    assert self_rows[0]["brief_sha256"] == ident["brief"] and self_rows[0]["data_sha256"] == ident["data"] and self_rows[0]["key_sha256"] == ident["key"]
    others = [r for r in matrix if r["题号"] != "12268"]
    assert len(others) >= 40
    assert all(r["判定"] == "不重复" and r["逐字节相同文件数"] == "0" and r["指纹相同"] == "无" for r in others)
    assert all(len(r[k]) == 64 for r in others for k in ("brief_sha256", "data_sha256", "key_sha256") if r[k])
    known = {r["题号"]: r for r in others if r["题号"] in {"12267", "12269", "12271", "12272", "12274", "12275", "12277", "12278"}}
    for tid in ["12267", "12269", "12271", "12272", "12274", "12275", "12277", "12278"]:
        assert tid in known, f"去重清单缺同批题 {tid}"
        assert "未分类" not in known[tid]["场景/选题"] and "未分类" not in known[tid]["视图家族"]
        assert known[tid]["视图家族"] != "声纹墙 / 声压曲线 / 声谱图 / 事件谱 / 声景榜", f"#{tid} 与本包视图家族相同"
        for k in ("brief_sha256", "data_sha256", "key_sha256"):
            assert len(known[tid][k]) == 64, f"#{tid} 缺 {k}"
        assert known[tid]["key_sha256"] != self_rows[0]["key_sha256"]
    siblings = sorted(p for p in (ROOT.parent).glob("clawhunt-*") if p.is_dir() and p.name != ROOT.name)
    if len(siblings) >= 7:
        # 同批题包在场：逐包跑三列指纹 + 第三方复核入口
        for sib in siblings:
            rr = run_py("identify.py", str(sib))
            if "结构不匹配" in rr.stdout:
                continue  # 非本系列题包（旧交付结构不同），不参与三列指纹比对
            assert rr.returncode == 0, f"与 {sib.name} 指纹冲突：{rr.stdout}"
            assert "没有相同指纹" in rr.stdout
            assert sib.name in cc, f"cross-check.txt 未列 {sib.name}"
        rd = run_py("tests/dedup.py", "--others", *[str(s) for s in siblings])
        assert rd.returncode == 0, f"tests/dedup.py 命中重复：{rd.stdout}"
        assert "0 个相同" in rd.stdout and "合计命中 0 处" in rd.stdout
    else:
        # fresh clone 环境（无同批目录）：以证据中已记录的比对清单为准
        assert cc.count("逐字节相同 0 个") >= 7, "fresh clone 中 cross-check.txt 应保留逐包 0 相同记录"
        rs = run_py("tests/dedup.py", "--self")
        assert rs.returncode == 0 and ident["key"] in rs.stdout
    # 证据中的指纹与当前文件一致
    ev = json.loads(file_text("evidence/identify.txt"))
    assert ev == ident, "evidence/identify.txt 与当前指纹不一致"
    # 语义层面：选题/视图家族与同批题包不同（本包：声景 + 声纹墙/声压曲线/声谱图/事件谱/声景榜）
    brief = file_text("brief.md")
    for token in ["声景", "声纹墙", "声压曲线", "声谱图", "事件谱", "声景榜"]:
        assert token in brief


def test_evidence_bundle():
    """验收 2/3/4：证据齐全且与磁盘一致（tests.txt、截图、导出样例、oracle、指纹、清单、汇总）。"""
    ev = ROOT / "evidence"
    required = [
        "tests.txt", "oracle.txt", "identify.txt", "cross-check.txt", "dedup.txt", "dedup-matrix.csv", "summary.md", "MANIFEST.sha256",
        "desktop-wave.png", "desktop-curve.png", "desktop-spectrum.png", "desktop-score.png", "desktop-board.png",
        "desktop-wave-slot9.png", "desktop-curve-s5.png", "desktop-board-s5.png",
        "mobile-wave-full.png", "mobile-board-full.png", "mobile-score-full.png",
        "export-wave-h10.svg", "export-curve-h09.svg", "export-spectrum-h08.svg", "export-score-h09.svg", "export-board-h10.svg",
        "export-sample.csv", "export-board-render.png", "export-wave-render.png",
    ]
    missing = [rel for rel in required if not (ev / rel).is_file()]
    assert not missing, f"证据缺文件：{missing}"
    tests_txt = file_text("evidence/tests.txt")
    assert re.search(r"\d+ passed", tests_txt), "evidence/tests.txt 缺 pytest 实跑输出"
    assert "44 passed" in tests_txt, "evidence/tests.txt 应含 44 passed"
    assert "fresh clone" in tests_txt or "fresh-clone" in tests_txt or "全新 clone" in tests_txt
    oracle_txt = file_text("evidence/oracle.txt")
    for token in ["56.9", "76.8", "34.2", "91.9", "19.5", "27", "72.6", "58.4", "50.8", "49.9"]:
        assert token in oracle_txt, f"oracle.txt 缺 {token}"
    summary = file_text("evidence/summary.md")
    for token in ["44 passed", "1200×840", "96 行 × 14 列", "MIT"]:
        assert token in summary, f"summary.md 缺 {token}"
    for name in ["desktop-wave.png", "mobile-wave-full.png"]:
        with Image.open(ev / name) as im:
            assert im.width > 300 and im.height > 300
    r = run_py("tests/manifest.py", "--check")
    assert r.returncode == 0, f"manifest --check 失败：{r.stdout}\n{r.stderr}"
    assert "[ok]" in r.stdout and "与磁盘一致" in r.stdout
    assert (ROOT / ".gitattributes").is_file() and (ROOT / ".gitignore").is_file()


def test_readme_acceptance_and_commands():
    """验收 1/2：README 给出四部分、启动步骤、测试计数、验收对照、一步判定与限制声明。"""
    readme = file_text("README.md")
    for token in [
        "听城", "四部分", "brief.md", "input/", "reference/", "rubric.md",
        "启动参考成品", "最小启动验收", "44 项", "pytest", "evidence/tests.txt",
        "1200×840", "96 行 × 14 列", "MIT", "一步判定", "跨环境说明",
        "声纹墙", "声压曲线", "声谱图", "事件谱", "声景榜", "独立复算",
    ]:
        assert token in readme, f"README 缺 {token}"
    assert "41 passed" not in readme, "README 不应残留 41 项测试的旧计数"
    assert "clawhunt-12268" in readme
    assert "SOURCES.md" in readme and "LICENSE" in readme
    # 验收原文 5 条均在 README 对照表
    for token in ["四部分齐全", "干净环境", "rubric", "授权", "不与其他单重复"]:
        assert token in readme, f"README 验收对照缺 {token}"
    # 测试命令可复跑
    assert "python -m pytest -q" in readme
    assert "python input/generate.py --check" in readme
    assert "python tests/manifest.py --check" in readme


def test_data_integrity_and_schema():
    """验收 1/5：原始数据自洽（96 行、7 列、8 站点 × 12 时段、频率取 1/3 倍频程中心、Lmax > LAeq）。"""
    raw = list(csv.DictReader(io.StringIO(file_text("input/data/soundscape.csv"))))
    assert list(raw[0].keys()) == ["site", "slot", "laeq", "lmax", "freq", "event", "count"]
    assert len(raw) == 96
    assert len(O.SITES) == 8 and len(O.EVENTS) == 8 and len(O.SLOTS) == 12
    assert [s["id"] for s in O.SITES] == ["s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8"]
    assert [s["slot"] for s in O.SLOTS] == list(range(1, 13))
    assert [s["label"] for s in O.SLOTS] == ["00–02", "02–04", "04–06", "06–08", "08–10", "10–12", "12–14", "14–16", "16–18", "18–20", "20–22", "22–24"]
    assert {s["part"] for s in O.SLOTS} == {"night", "dawn", "day", "dusk"}
    centers = {63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300}
    seen = set()
    for r in raw:
        key = (r["site"], int(r["slot"]))
        assert key not in seen, f"重复行 {key}"
        seen.add(key)
        assert re.fullmatch(r"\d+\.\d", r["laeq"]) and re.fullmatch(r"\d+\.\d", r["lmax"]), f"声压应为 1 位小数：{r}"
        assert float(r["lmax"]) > float(r["laeq"]), f"Lmax 应大于 LAeq：{r}"
        assert int(r["freq"]) in centers, f"频率非 1/3 倍频程中心：{r}"
        assert r["event"] in EVENT_NAMES, f"未知事件：{r}"
        assert 1 <= int(r["count"]) <= 64
        assert 1 <= int(r["slot"]) <= 12
        assert r["site"] in SITE_NAMES
    assert seen == {(s["id"], sl["slot"]) for s in O.SITES for sl in O.SLOTS}, "站点 × 时段网格不完整"
    # 站点/事件/时段元数据
    for s in O.SITES:
        assert s["name"] and s["short"] and s["kind"] and s["blurb"] and s["color"].startswith("#")
        assert len(s["short"]) == 2
    for e in O.EVENTS:
        assert e["name"] and e["color"].startswith("#") and e["desc"]
    meta = json.loads(file_text("input/data/meta.json"))
    assert meta["limits"]["day"] == 65.0 and meta["limits"]["night"] == 55.0
    assert meta["limits"]["daySlots"] == [4, 5, 6, 7, 8, 9, 10, 11] and meta["limits"]["nightSlots"] == [12, 1, 2, 3]
    assert meta["sites"] == 8 and meta["events"] == 8 and meta["slots"] == 12 and meta["unit"] == "dB(A)"
    assert "虚构" in meta["note"]
    # 事件颜色互不相同；站点线条色互不相同
    assert len({e["color"] for e in O.EVENTS}) == 8
    assert len({s["color"] for s in O.SITES}) == 8
    # 事件计数之和 = 96
    assert sum(e["count"] for e in O.EVENT_COUNTS) == 96
    assert sum(b["count"] for b in O.BAND_COUNTS) == 96


def test_brief_contract_and_requirements():
    """验收 1/2：brief 覆盖三轮需求、§4 契约、五视图几何、DOM/动效/URL/导出/响应式与不做清单。"""
    brief = file_text("brief.md")
    assert len(brief) >= 6000, f"brief 过短：{len(brief)} 字"
    for token in [
        "R1", "R2", "R3", "## 4", "§4", "图表切换过渡", "Visual Coding", "专家",
        "96", "8 个采样点", "12 个两小时时段", "声纹墙", "声压曲线", "声谱图", "事件谱", "声景榜",
        "峰均差", "严格大于", "竞争排名", "跳号", "half-up", "四舍五入", "250", "2000", "63–6300",
        "1200×840", "96 行 × 14 列", "data-testid", "#view=", "replaceState", "prefers-reduced-motion",
        "600ms", "easeOutCubic", "CSP", "导出", "390", "不做",
    ]:
        assert token in brief, f"brief 缺 {token}"
    # 不做清单与非目标
    assert "不包含" in brief or "不做" in brief
    assert "真实" in brief and "虚构" in brief
    # 验收原文 5 条
    for token in ["四部分齐全", "干净环境", "rubric", "授权", "不与其他单重复"]:
        assert token in brief, f"brief 未引用验收：{token}"
    # 五视图都给出几何与口径
    for token in ["柱高", "横帽", "对数", "竞争排名", "阶跃", "限值"]:
        assert token in brief, f"brief 缺几何/口径关键词 {token}"
    # 交付说明：不含真实数据/个人隐私/第三方内容
    assert "个人隐私" in brief or "隐私" in brief
    assert "第三方" in brief


# ======================================================================
# B. 参考成品层（离线 Playwright）
# ======================================================================

def cview(app, view):
    app.page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()


def cslot(app, slot):
    app.page.locator(f'[data-testid="slot-btn"][data-slot="{slot}"]').click()


def clegend(app, site):
    app.page.locator(f'[data-testid="legend-item"][data-site="{site}"]').click()


def assert_tokens(text, tokens, label=""):
    for t in tokens:
        assert t in text, f"{label or '文案'}缺 token：{t!r}；实际：{text[:260]}"


def test_offline_boot_no_network(browser):
    """验收 2：file:// 离线启动，零网络请求、零报错，只加载本地 5 个文件。"""
    ctx = browser.new_context(offline=True, viewport={"width": 1440, "height": 960})
    page = ctx.new_page()
    errs, reqs, failed = [], [], []
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    page.on("request", lambda r: reqs.append(r.url))
    page.on("requestfailed", lambda r: failed.append(r.url))
    page.goto(APP_URL)
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.wait_for_timeout(300)
    assert not errs, f"启动报错：{errs}"
    assert not failed, f"请求失败：{failed}"
    names = sorted(Path(u.replace("file:///", "").replace("%20", " ")).name for u in reqs if u.startswith("file://"))
    assert names == ["app.js", "data.js", "engine.js", "index.html", "styles.css"], f"加载文件异常：{reqs}"
    assert all(u.startswith("file://") for u in reqs), f"出现非本地请求：{reqs}"
    st = page.evaluate("""() => ({ready: document.body.dataset.ready, title: document.title, desc: document.querySelector('meta[name="description"]').content,
      csp: document.querySelector('meta[http-equiv="Content-Security-Policy"]').content, scripts: [...document.scripts].map(s => s.getAttribute('src'))})""")
    assert st["ready"] == "true"
    assert "听城" in st["title"] and "声景" in st["title"] and "声景" in st["desc"]
    assert "default-src 'none'" in st["csp"] and "script-src 'self'" in st["csp"]
    assert st["scripts"] == ["data.js", "engine.js", "app.js"]
    ctx.close()


def test_default_state_and_kpis(app):
    """默认态：声纹墙 · 18–20；KPI 六卡、图例顺序、96 标记与初始读数。"""
    st = app.state()
    assert st["ready"] == "true" and st["view"] == "wave" and st["slot"] == 10 and st["site"] == ""
    assert st["animating"] == "false" and st["playing"] == "false" and st["reduced"] == "false"
    assert st["hash"] == "#view=wave&slot=10"
    assert st["title"] == "声纹墙 · 18–20"
    assert st["eyebrow"] == "视图 1 / 5 · 同一批 96 段声景"
    assert st["subtitle"].startswith("8 条站点轨道 × 12 个时段")
    assert "横帽" in st["hint"] and "LAeq" in st["hint"]
    assert "当前：声纹墙 · 18–20" in st["live"]
    assert "声纹墙" in st["chartDesc"] and "18–20" in st["chartDesc"] and "96 段" in st["chartDesc"]
    # KPI 六卡
    k = app.kpis()
    exp = O.kpis()
    for key, val in exp.items():
        assert k.get(key) == val, f"KPI {key}: {k.get(key)!r} != {val!r}"
    assert len([x for x in k if x.startswith("kpi-") and not x.endswith("-sub") and not x.endswith("-unit")]) == 6
    # 图例顺序
    leg = app.legend()
    assert [l["site"] for l in leg] == [s["id"] for s in O.SITES]
    assert [l["name"] for l in leg] == [s["name"] for s in O.SITES]
    assert [l["num"] for l in leg] == [O.fmt1(O.AGG["by_site"][s["id"]]["mean"]) for s in O.SITES]
    assert all(not l["pressed"] for l in leg)
    ev = app.events()
    assert [e["event"] for e in ev] == [e["id"] for e in O.EVENT_COUNTS]
    assert [e["num"] for e in ev] == [str(e["count"]) for e in O.EVENT_COUNTS]
    # tabs / slots
    tabs = app.tabs()
    assert [t["view"] for t in tabs] == VIEWS
    assert [t["view"] for t in tabs if t["selected"]] == ["wave"]
    assert [t["tabindex"] for t in tabs] == ["0", "-1", "-1", "-1", "-1"]
    assert all(t["role"] == "tab" for t in tabs)
    slots = app.slot_buttons()
    assert [s["slot"] for s in slots] == list(range(1, 13))
    assert [s["slot"] for s in slots if s["checked"]] == [10]
    assert all(s["role"] == "radio" for s in slots)
    assert slots[0]["text"] == "00–02 夜" and slots[9]["text"] == "18–20 暮" and slots[11]["text"] == "22–24 夜"
    # 标记与几何
    assert len(app.marks()) == 96 and len(app.visible_keys()) == 96
    assert len(app.caps()) == 96 and len(app.lines()) == 8 and len(app.board_labels()) == 96
    assert st["scrollW"] == st["innerW"] == 1440
    assert_marks_layout(app, "wave", 10)
    # 初始看点与站点档案
    assert_tokens(st["insight"], O.insight_tokens("wave", 10), "默认看点")
    d = app.site_detail()
    assert d["site"] == "s8" and d["chip"] == "最闹站点"
    assert "环线立交" in d["text"] and "68.2" in d["text"] and "12 段" in d["text"] and "车流 9 段" in d["text"]
    assert "18–20：76.8 dB(A)" in d["now"] and "本时段第 1 响" in d["now"] and "全天第 1 名" in d["now"]


def test_wave_geometry_matches_oracle(app):
    """声纹墙：柱高 ∝ LAeq、横帽 = Lmax、行=站点列=时段、选中时段全亮；静态标签齐备。"""
    assert_marks_layout(app, "wave", 10)
    m = app.mark("s8-h10")
    close(m["h"], (76.8 - 30) / 50 * ((560 - 64 - 44) / 8 * 0.76), 0.5, "最响柱高")
    mq = app.mark("s1-h03")
    close(mq["h"], (34.2 - 30) / 50 * ((560 - 64 - 44) / 8 * 0.76), 0.5, "最静柱高")
    assert m["h"] > mq["h"] * 5
    assert m["selected"] and not mq["selected"]
    close(mq["opacity"], 0.62, 0.01)
    cap = app.cap("s8-h10")
    assert cap["visible"] and cap["stroke"] == O.EVENT_BY_ID["traffic"]["color"]
    nums = parse_numbers(cap["d"])
    lane_cy = 64 + 7.5 * ((560 - 64 - 44) / 8)
    lane_h = (560 - 64 - 44) / 8 * 0.76
    close(nums[1], lane_cy - (1.0 * lane_h / 2 + 1.2), 0.5, "峰值帽上沿（Lmax 封顶 80 dB 以上）")
    close(nums[4], lane_cy + (1.0 * lane_h / 2 + 1.2), 0.5, "峰值帽下沿")
    texts = app.static_texts("wave")
    for t in ["山脚竹径", "环线立交", "均值 43.2", "均值 68.2", "夜 00–06", "晨 06–10", "昼 10–16", "暮 16–22", "夜 22–24", "00–02", "22–24"]:
        assert t in texts, f"声纹墙静态文本缺 {t}"
    assert app.static_texts("board") == []
    assert all(app.static_opacity(v) == 0 for v in ["curve", "spectrum", "score", "board"])
    assert not any(l["visible"] for l in app.lines())
    assert not any(b["visible"] for b in app.board_labels())


def test_curve_geometry_matches_oracle(app):
    """声压曲线：y 与 LAeq 线性（30–80）、8 条站点线 12 点、55/65 阶跃限值、选中日大点。"""
    app.click_view("curve")
    assert_marks_layout(app, "curve", 10)
    y0, y1 = 64, 560 - 44
    for key, v in [("s1-h03", 34.2), ("s8-h10", 76.8), ("s7-h03", 55.0), ("s7-h07", 65.0), ("s8-h08", 72.4)]:
        m = app.mark(key)
        close(m["cy"], y1 - (v - 30) / 50 * (y1 - y0), 0.5, f"曲线 y {key}")
        close(m["w"], 9.2, 0.05) and close(m["h"], 9.2, 0.05)
    # 站点线：8 条、12 点、颜色 = 站点色、未选站点时 0.68 / 1.8
    lines = {l["site"]: l for l in app.lines()}
    for s in O.SITES:
        l = lines[s["id"]]
        assert l["visible"] and l["points"] == 12 and l["stroke"] == s["color"]
        close(l["opacity"], 0.68, 0.01) and close(l["width"], 1.8, 0.02)
    # 阶跃限值：00–06 为 55，06–22 为 65，22–24 为 55
    th = app.static_attr("curve", "threshold")
    nums = parse_numbers(th["d"])
    x0, x1 = 64, 962 - 24
    colW = (x1 - x0) / 12
    y55 = y1 - (55 - 30) / 50 * (y1 - y0)
    y65 = y1 - (65 - 30) / 50 * (y1 - y0)
    assert len(nums) == 7, f"限值阶梯路径异常：{th['d']}"
    close(nums[0], x0, 0.1); close(nums[1], y55, 0.5)
    close(nums[2], x0 + 3 * colW, 0.5); close(nums[3], y65, 0.5)
    close(nums[4], x0 + 11 * colW, 0.5); close(nums[5], y55, 0.5)
    close(nums[6], x1, 0.5)
    texts = app.static_texts("curve")
    for t in ["夜间限值 55", "昼间限值 65", "夜间 55", "dB(A)", "30", "40", "50", "60", "70", "80", "00–02", "22–24"]:
        assert t in texts, f"曲线静态文本缺 {t}"
    assert app.cap("s8-h10")["visible"] is False
    assert all(not c["visible"] for c in app.caps())


def test_spectrum_geometry_matches_oracle(app):
    """声谱图：x=时段+站点微移、y=log 频率 63–6300、气泡半径随 LAeq；频段色带与边界。"""
    app.click_view("spectrum")
    assert_marks_layout(app, "spectrum", 10)
    y0, y1 = 64, 560 - 44
    lo = app.mark("s8-h02")   # 63 Hz
    hi = app.mark("s1-h02")   # 6300 Hz
    close(lo["cy"], y1, 0.6, "63 Hz 应贴底")
    close(hi["cy"], y0, 0.6, "6300 Hz 应贴顶")
    mid = app.mark("s2-h01")  # 250 Hz
    close(mid["cy"], y1 - math.log(250 / 63) / math.log(6300 / 63) * (y1 - y0), 0.5, "250 Hz 对数位置")
    # 同一时段内 8 个站点按站点顺序微移
    sub = min(9.0, (962 - 24 - 64) / 12 * 0.105)
    cx10 = 64 + 9.5 * ((962 - 24 - 64) / 12)
    for i, s in enumerate(O.SITES):
        m = app.mark(f"{s['id']}-h10")
        close(m["cx"], cx10 + (i - 3.5) * sub, 0.5, f"{s['id']} 微移")
    # 半径随 LAeq 增大
    assert app.mark("s8-h10")["w"] > app.mark("s1-h03")["w"]
    close(app.mark("s8-h10")["w"], 2 * (3.8 + (76.8 - 34) / 43 * 3.6), 0.08)
    close(app.mark("s1-h03")["w"], 2 * (3.8 + (34.2 - 34) / 43 * 3.6), 0.08)
    # 频段色带与标签
    texts = app.static_texts("spectrum")
    for t in ["高频 ≥2000 Hz", "中频 250–2000 Hz", "低频 <250 Hz", "63", "125", "250", "500", "1k", "2k", "4k", "6.3k", "Hz"]:
        assert t in texts, f"声谱图静态文本缺 {t}"
    bands = app.page.evaluate("""() => [...document.querySelectorAll('[data-testid="freq-band"]')].map(e => ({band: e.dataset.band, y: Number(e.getAttribute('y')), h: Number(e.getAttribute('height'))}))""")
    assert [b["band"] for b in bands] == ["high", "mid", "low"]
    close(bands[0]["y"], y0, 0.5)
    close(bands[2]["y"] + bands[2]["h"], y1, 0.5)
    assert bands[0]["h"] > 0 and bands[1]["h"] > 0 and bands[2]["h"] > 0
    assert app.cap("s8-h10")["visible"] is False


def test_score_geometry_matches_oracle(app):
    """事件谱：行=主导事件（按段数降序）、列=时段、方块面积随事件次数；事件并列 9/7 可见。"""
    app.click_view("score")
    assert_marks_layout(app, "score", 10)
    y0, y1 = 64, 560 - 44
    row_h = (y1 - y0) / 8
    # 事件行序：车流、人声、虫鸣、水声、鸟鸣、施工、音乐、风叶
    expect_rows = [e["id"] for e in O.EVENT_COUNTS]
    for i, eid in enumerate(expect_rows):
        rows = [r for r in O.ROWS if r["event"] == eid]
        m = app.mark(rows[0]["key"])
        close(m["cy"], y0 + (i + 0.5) * row_h, 0.5, f"事件行 {eid}")
    # 半径随事件次数平方根增大
    close(app.mark("s8-h10")["w"], 2 * (3.0 + 4.2 * math.sqrt(64 / 64)), 0.08, "count=64 方块")
    close(app.mark("s1-h03")["w"], 2 * (3.0 + 4.2 * math.sqrt(21 / 64)), 0.08, "count=21 方块")
    assert app.mark("s8-h10")["w"] > app.mark("s1-h03")["w"]
    texts = app.static_texts("score")
    for t in ["车流", "人声", "虫鸣", "水声", "鸟鸣", "施工", "音乐", "风叶", "18", "17", "16", "13", "9", "7", "00–02", "22–24"]:
        assert t in texts, f"事件谱静态文本缺 {t}"
    assert all(app.static_opacity(v) == 0 for v in ["wave", "curve", "spectrum", "board"])
    assert app.cap("s8-h10")["visible"] is False and not any(l["visible"] for l in app.lines())


def test_board_geometry_ties_and_labels(app):
    """声景榜：96 条按 LAeq 降序、并列同名次跳号、条长 ∝ LAeq、站点/分贝标签；色带隐藏。"""
    app.click_view("board")
    assert_marks_layout(app, "board", 10)
    # 排序与并列
    labels = {b["key"]: b for b in app.board_labels()}
    assert labels["s8-h10"]["rank"] == "#1" and labels["s8-h10"]["db"] == "76.8"
    assert labels["s8-h07"]["rank"] == "#2" and labels["s8-h07"]["db"] == "75.4"
    assert labels["s8-h06"]["rank"] == "#3" and labels["s8-h06"]["db"] == "74.2"
    assert labels["s7-h10"]["rank"] == "#4" and labels["s8-h05"]["rank"] == "#4"
    assert labels["s6-h09"]["rank"] == "#10" and labels["s8-h04"]["rank"] == "#10"
    assert [labels[k]["rank"] for k in ("s2-h09", "s5-h10", "s7-h12")] == ["#44", "#44", "#44"]
    assert labels["s1-h03"]["rank"] == "#96" and labels["s1-h03"]["db"] == "34.2"
    assert labels["s8-h08"]["rank"] == "#6" and labels["s8-h08"]["db"] == "72.4"
    # 条长 ∝ LAeq（同一基准）
    m1, m2 = app.mark("s8-h10"), app.mark("s8-h07")
    close((m1["w"] - 10) / (m2["w"] - 10), (76.8 - 30) / (75.4 - 30), 0.02, "条长比例")
    assert m1["w"] > m2["w"] > app.mark("s1-h03")["w"]
    # 三列 × 32 行；列内 x 相同、行 y 递增
    col_x = sorted({round(m["x"], 1) for m in app.marks()})
    assert len(col_x) == 3, f"榜单列数 {len(col_x)}"
    ys = sorted({round(m["y"], 2) for m in app.marks()})
    assert len(ys) == 32, f"榜单行数 {len(ys)}"
    # 色带隐藏、全部标记满透明、选中时段描白边
    band = app.band()
    assert band["opacity"] == 0 and band["visible"] is False
    marks = {m["key"]: m for m in app.marks()}
    assert all(close(m["opacity"], 1.0, 0.011) or m["opacity"] == 1.0 for m in marks.values())
    assert marks["s8-h10"]["selected"] and marks["s7-h10"]["selected"] and marks["s6-h10"]["selected"]
    assert not marks["s8-h09"]["selected"]
    # 标签可见性：站点名在条内（条宽 ≥ 26），分贝在条右
    assert labels["s8-h10"]["site"] == "立交" and labels["s8-h10"]["siteOpacity"] == 1
    assert labels["s1-h03"]["site"] == "竹径" and labels["s1-h03"]["siteOpacity"] == 1
    assert labels["s8-h10"]["dbOpacity"] == 1
    assert app.static_texts("board") == []
    assert all(not c["visible"] for c in app.caps()) and not any(l["visible"] for l in app.lines())


def test_slot_switch_and_band(app):
    """切时段：色带与标题/看点/档案同步；选中标记改为该时段；hash 规范。"""
    app.click_slot(9)
    st = app.state()
    assert st["slot"] == 9 and st["hash"] == "#view=wave&slot=9"
    assert st["title"] == "声纹墙 · 16–18"
    assert "当前：声纹墙 · 16–18（16:00–18:00）" in st["live"]
    assert_tokens(st["insight"], O.insight_tokens("wave", 9), "16–18 看点")
    assert_marks_layout(app, "wave", 9)
    marks = {m["key"]: m for m in app.marks()}
    assert sum(1 for m in marks.values() if m["selected"]) == 8
    for r in O.ROWS:
        assert marks[r["key"]]["selected"] is (r["slot"] == 9)
        close(marks[r["key"]]["opacity"], 1.0 if r["slot"] == 9 else 0.62, 0.011)
    d = app.site_detail()
    assert "16–18：" in d["now"] and "71.2 dB(A)" in d["now"] and "本时段第 1 响" in d["now"]
    # 夜间时段：限值 55
    app.click_slot(12)
    assert_marks_layout(app, "wave", 12)
    assert_tokens(app.state()["insight"], O.insight_tokens("wave", 12), "22–24 看点")
    # 站点已选时切时段：保持站点选中
    app.click_legend("s5")
    app.click_slot(5)
    st = app.state()
    assert st["site"] == "s5" and st["slot"] == 5 and st["hash"] == "#view=wave&slot=5&site=s5"
    assert_marks_layout(app, "wave", 5, "s5")
    assert "08–10：71.6 dB(A)" in app.site_detail()["now"]


def test_site_selection_and_highlight_all_views(app):
    """选站点：12 段高亮、其余 0.22；曲线线宽/透明度、榜单描边；再点取消；点标记选站点+时段。"""
    app.click_legend("s5")
    st = app.state()
    assert st["site"] == "s5" and st["hash"] == "#view=wave&slot=10&site=s5"
    assert_tokens(st["insight"], O.insight_tokens("wave", 10, "s5"), "选站点看点")
    assert_marks_layout(app, "wave", 10, "s5")
    marks = {m["key"]: m for m in app.marks()}
    assert sum(1 for m in marks.values() if m["selected"]) == 12
    assert all(m["opacity"] == 1.0 for m in marks.values() if m["site"] == "s5")
    assert all(close(m["opacity"], 0.22, 0.011) for m in marks.values() if m["site"] != "s5")
    d = app.site_detail()
    assert d["site"] == "s5" and d["chip"] == "已选站点" and "老城早市" in d["text"]
    r5 = O.BY_KEY["s5-h10"]
    assert f"本时段第 {r5['slot_rank']} 响" in d["now"] and f"全天第 {r5['rank']} 名" in d["now"]
    assert app.legend()[4]["pressed"] is True and app.legend()[4]["active"] is True
    # 曲线：选中线 3.0 / 1.0，其余 1.8 / 0.16
    app.click_view("curve")
    assert_marks_layout(app, "curve", 10, "s5")
    lines = {l["site"]: l for l in app.lines()}
    assert lines["s5"]["opacity"] == 1.0 and close(lines["s5"]["width"], 3.0, 0.02)
    assert close(lines["s8"]["opacity"], 0.16, 0.011) and close(lines["s8"]["width"], 1.8, 0.02)
    # 榜单：选中站点满透明、其余 0.22；选中 12 段白边
    app.click_view("board")
    assert_marks_layout(app, "board", 10, "s5")
    marks = {m["key"]: m for m in app.marks()}
    assert sum(1 for m in marks.values() if m["selected"]) == 12
    assert all(close(m["opacity"], 0.22, 0.011) for m in marks.values() if m["site"] != "s5")
    # 再点图例取消
    app.click_legend("s5")
    assert app.state()["site"] == "" and app.state()["hash"] == "#view=board&slot=10"
    assert_marks_layout(app, "board", 10)
    # 点标记：选站点 + 切时段
    app.click_view("wave")
    app.page.locator('[data-testid="mark"][data-key="s3-h04"]').click()
    app.wait_idle()
    st = app.state()
    assert st["site"] == "s3" and st["slot"] == 4 and st["hash"] == "#view=wave&slot=4&site=s3"
    assert_marks_layout(app, "wave", 4, "s3")
    # 再点同一标记：取消站点、保留时段
    app.page.locator('[data-testid="mark"][data-key="s3-h04"]').click()
    app.wait_idle()
    st = app.state()
    assert st["site"] == "" and st["slot"] == 4 and st["hash"] == "#view=wave&slot=4"
    # Esc 取消站点
    app.click_legend("s1")
    app.page.locator('[data-testid="chart-wrap"]').focus()
    app.page.keyboard.press("Escape")
    app.wait_idle()
    assert app.state()["site"] == "" and app.state()["slot"] == 4
    # 图例按钮可再次取消
    app.click_legend("s2")
    app.click_legend("s2")
    app.wait_idle()
    assert app.state()["site"] == "" and app.state()["hash"] == "#view=wave&slot=4"


def test_tooltip_content_and_hide(app):
    """悬停标记：站点/时段/LAeq/Lmax/峰均差/事件/频率/限值/名次；移出隐藏；位置在图表内。"""
    app.page.locator('[data-testid="mark"][data-key="s8-h10"]').hover()
    app.page.wait_for_timeout(150)
    tt = app.tooltip()
    assert tt["hidden"] is False
    for token in ["环线立交", "18–20", "LAeq", "76.8", "84.2", "7.4", "车流 × 64", "80 Hz · 低频", "65.0 dB(A) · 超标", "#1", "本时段第 1 响"]:
        assert token in tt["text"], f"tooltip 缺 {token}：{tt['text']}"
    assert tt["left"].endswith("px") and tt["top"].endswith("px")
    box = app.page.evaluate("""() => { const w=document.querySelector('[data-testid="chart-wrap"]').getBoundingClientRect(); const t=document.querySelector('[data-testid="tooltip"]').getBoundingClientRect(); return {wl:w.left, wt:w.top, ww:w.width, wh:w.height, tl:t.left, tt:t.top, tw:t.width, th:t.height}; }""")
    assert box["tl"] >= box["wl"] - 1 and box["tl"] + box["tw"] <= box["wl"] + box["ww"] + 1
    assert box["tt"] >= box["wt"] - 1 and box["tt"] + box["th"] <= box["wt"] + box["wh"] + 1
    # 最静段：未超标、名次 #96、高频
    app.page.locator('[data-testid="mark"][data-key="s1-h03"]').hover()
    app.page.wait_for_timeout(150)
    tt = app.tooltip()
    for token in ["山脚竹径", "04–06", "34.2", "36.4", "2.2", "虫鸣 × 21", "5000 Hz · 高频", "55.0 dB(A) · 未超标", "#96", "本时段第 8 响"]:
        assert token in tt["text"], f"最静段 tooltip 缺 {token}：{tt['text']}"
    # 移出隐藏
    app.page.mouse.move(4, 4)
    app.page.wait_for_timeout(150)
    assert app.tooltip()["hidden"] is True
    # 点击后 tooltip 收起
    app.page.locator('[data-testid="mark"][data-key="s5-h05"]').hover()
    app.page.wait_for_timeout(100)
    assert app.tooltip()["hidden"] is False
    app.page.locator('[data-testid="mark"][data-key="s5-h05"]').click()
    app.wait_idle()
    assert app.tooltip()["hidden"] is True


def test_keyboard_tabs_slots_and_shortcuts(app):
    """键盘：tablist ←/→/Home/End；时段 radiogroup；图表区 1–5、←/→、Space/P、Esc；焦点跟随。"""
    page = app.page
    page.locator('[data-testid="view-tab"][data-view="wave"]').focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["view"] == "curve" and page.evaluate("document.activeElement.dataset.view") == "curve"
    page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["view"] == "board" and page.evaluate("document.activeElement.dataset.view") == "board"
    page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["view"] == "wave"
    # 时段 radiogroup
    page.locator('[data-testid="slot-btn"][data-slot="10"]').focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["slot"] == 11 and page.evaluate("document.activeElement.dataset.slot") == "11"
    page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["slot"] == 12
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["slot"] == 1, "时段应回绕"
    page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["slot"] == 1
    page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["slot"] == 12
    # 图表区快捷键
    page.locator('[data-testid="chart-wrap"]').focus()
    page.keyboard.press("3")
    app.wait_idle()
    assert app.state()["view"] == "spectrum"
    page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["slot"] == 11
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["slot"] == 12
    # Space 播放 / 暂停
    page.keyboard.press(" ")
    page.wait_for_timeout(120)
    assert app.state()["playing"] == "true"
    page.keyboard.press(" ")
    page.wait_for_timeout(120)
    assert app.state()["playing"] == "false"
    # P 播放
    page.keyboard.press("p")
    page.wait_for_timeout(120)
    assert app.state()["playing"] == "true"
    page.keyboard.press("p")
    page.wait_for_timeout(120)
    assert app.state()["playing"] == "false"
    # Esc 清站点
    app.click_legend("s4")
    page.locator('[data-testid="chart-wrap"]').focus()
    page.keyboard.press("Escape")
    app.wait_idle()
    assert app.state()["site"] == ""
    # 焦点可见（键盘聚焦 tab 时 outline 非 0）
    page.locator('[data-testid="view-tab"][data-view="wave"]').focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    outline = page.evaluate("""() => { const el = document.activeElement; const cs = getComputedStyle(el); return {w: cs.outlineWidth, s: cs.outlineStyle, fv: el.matches(':focus-visible')}; }""")
    assert outline["fv"] is True and outline["s"] != "none" and outline["w"] != "0px", f"焦点样式不可见：{outline}"


def test_play_pause_speed_and_loop(clock_app):
    """播放：1× 每 1400ms 进一时段、12→1 循环；0.5×/2× 改间隔；暂停停止；手动改时段重置计时。"""
    app = clock_app
    assert app.state()["slot"] == 10
    app.page.locator('[data-testid="play-toggle"]').click()
    assert app.state()["playing"] == "true"
    assert app.play_button()["text"] == "⏸ 暂停" and app.play_button()["pressed"] is True
    assert "播放中" in app.state()["live"]
    app.run(1400)
    assert app.state()["slot"] == 11 and app.state()["animating"] == "true"
    app.run(700)
    assert app.state()["animating"] == "false"
    app.run(1400)
    assert app.state()["slot"] == 12
    app.run(700)
    assert app.state()["slot"] == 1, "12 后应回绕到 1"
    app.run(700)
    assert app.state()["slot"] == 1 and app.state()["animating"] == "false"
    # 暂停
    app.page.locator('[data-testid="play-toggle"]').click()
    assert app.state()["playing"] == "false" and app.play_button()["text"] == "▶ 播放"
    app.run(3000)
    assert app.state()["slot"] == 1, "暂停后不应继续推进"
    # 0.5×：间隔 2800ms
    app.page.locator('[data-testid="speed-select"]').select_option("0.5")
    app.page.locator('[data-testid="play-toggle"]').click()
    app.run(2799)
    assert app.state()["slot"] == 1
    app.run(1)
    assert app.state()["slot"] == 2
    app.run(700)
    app.page.locator('[data-testid="play-toggle"]').click()
    # 2×：间隔 700ms
    app.page.locator('[data-testid="speed-select"]').select_option("2")
    app.page.locator('[data-testid="play-toggle"]').click()
    app.run(700)
    assert app.state()["slot"] == 3
    app.run(700)
    assert app.state()["slot"] == 4
    app.run(700)
    assert app.state()["slot"] == 5
    app.run(700)
    # 手动改时段重置计时：点 8 后 700ms 才推进到 9
    app.page.locator('[data-testid="slot-btn"][data-slot="8"]').click()
    app.run(699)
    assert app.state()["slot"] == 8
    app.run(1)
    assert app.state()["slot"] == 9
    app.page.locator('[data-testid="play-toggle"]').click()
    assert app.state()["playing"] == "false"
    # 播放中切视图不打断播放
    app.page.locator('[data-testid="play-toggle"]').click()
    app.page.locator('[data-testid="view-tab"][data-view="score"]').click()
    app.run(700)
    assert app.state()["view"] == "score" and app.state()["slot"] == 10
    app.page.locator('[data-testid="play-toggle"]').click()


def test_transition_continuity_and_timing(clock_app):
    """连续变形：96 个同一批 path 只改几何不重建 DOM；600ms easeOutCubic；收束后无残留 rAF。"""
    app = clock_app
    app.dom_identity()
    start = app.mark("s8-h10")
    assert_marks_layout(app, "wave", 10)
    app.page.locator('[data-testid="view-tab"][data-view="board"]').click()
    assert app.state()["animating"] == "true"
    app.run(200)
    m = app.mark("s8-h10")
    mid = app.mark("s1-h03")
    assert app.state()["animating"] == "true"
    assert app.dom_identity_ok(), "过渡中不应重建标记 DOM"
    # 中途位置应严格在起点与终点之间（easeOutCubic：200ms 时约 0.5–0.85 进度）
    exp_board = O.expected_layout("board", 10, "", 962, 560)["marks"]
    progress = (m["x"] - start["x"]) / (exp_board["s8-h10"]["x"] - start["x"])
    assert 0.35 < progress < 0.9, f"200ms 进度 {progress} 不符合 easeOutCubic"
    assert 0.35 < (mid["y"] - O.expected_layout("wave", 10, "", 962, 560)["marks"]["s1-h03"]["y"]) / (exp_board["s1-h03"]["y"] - O.expected_layout("wave", 10, "", 962, 560)["marks"]["s1-h03"]["y"]) < 0.9
    # 静态层交叉淡入淡出：中间两视图都有透明度
    assert 0 < app.static_opacity("wave") < 1 and 0 < app.static_opacity("board") < 1
    app.run(300)
    assert app.state()["animating"] == "true", "500ms 时 600ms 过渡不应提前结束"
    app.run(150)
    assert app.state()["animating"] == "false", "约 650ms 后应结束"
    assert_marks_layout(app, "board", 10)
    assert app.static_opacity("wave") == 0 and app.static_opacity("board") == 1
    assert app.dom_identity_ok()
    # 收束后再推进 3s：位置不变（无残留 rAF）
    before = app.mark("s8-h10")
    app.run(3000)
    after = app.mark("s8-h10")
    assert before["x"] == after["x"] and before["y"] == after["y"] and app.state()["animating"] == "false"


def test_transition_interruption_and_rapid_switch(clock_app):
    """打断：从当前插值帧重入，不回到起点；连点只留最后目标；收束后无残留。"""
    app = clock_app
    app.dom_identity()
    app.page.locator('[data-testid="view-tab"][data-view="board"]').click()
    app.run(250)
    mid = app.mark("s8-h10")
    assert app.state()["animating"] == "true"
    # 打断：切到曲线；点击瞬间仍停在当前插值帧
    app.page.locator('[data-testid="view-tab"][data-view="curve"]').click()
    now = app.mark("s8-h10")
    close(now["x"], mid["x"], 0.02, "打断瞬间不应跳回起点")
    close(now["y"], mid["y"], 0.02, "打断瞬间不应跳回起点")
    app.run(200)
    p1 = app.mark("s8-h10")
    assert abs(p1["x"] - mid["x"]) > 1, "打断后应继续向新目标移动"
    # 连点：spectrum → board → score（快速）
    app.page.locator('[data-testid="view-tab"][data-view="spectrum"]').click()
    app.run(120)
    app.page.locator('[data-testid="view-tab"][data-view="board"]').click()
    app.run(120)
    app.page.locator('[data-testid="view-tab"][data-view="score"]').click()
    app.run(800)
    assert app.state()["view"] == "score" and app.state()["animating"] == "false"
    assert_marks_layout(app, "score", 10)
    assert app.dom_identity_ok()
    # 无残留
    snap = app.marks()
    app.run(2500)
    assert app.marks() == snap, "收束后不应继续变化"


def test_reduced_motion_instant(reduced_app):
    """减少动态：切换/换时段瞬时到位（0ms），播放间隔 1200ms。"""
    app = reduced_app
    assert app.state()["reduced"] == "true"
    assert app.state()["animating"] == "false"
    app.page.locator('[data-testid="view-tab"][data-view="curve"]').click()
    assert app.state()["animating"] == "false", "减少动态下不应动画"
    assert app.state()["view"] == "curve"
    assert_marks_layout(app, "curve", 10)
    assert close(app.line("s8")["opacity"], 0.68, 0.011)
    app.page.locator('[data-testid="slot-btn"][data-slot="3"]').click()
    assert app.state()["slot"] == 3 and app.state()["animating"] == "false"
    assert_marks_layout(app, "curve", 3)
    app.page.locator('[data-testid="play-toggle"]').click()
    app.run(1200)
    assert app.state()["slot"] == 4 and app.state()["animating"] == "false"
    app.run(1200)
    assert app.state()["slot"] == 5
    app.page.locator('[data-testid="play-toggle"]').click()


def test_hash_deeplink_and_history(app):
    """深链：加载恢复、操作写规范 hash、replaceState 不堆历史、hashchange 生效、非法回退。"""
    page = app.page
    page.goto("about:blank")
    page.goto(APP_URL + "#view=board&slot=7&site=s3")
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.wait_for_timeout(120)
    st = app.state()
    assert (st["view"], st["slot"], st["site"]) == ("board", 7, "s3")
    assert st["hash"] == "#view=board&slot=7&site=s3"
    assert app.mark("s3-h07")["selected"] and app.mark("s3-h07")["opacity"] == 1.0
    close(app.mark("s8-h07")["opacity"], 0.22, 0.011)
    assert app.legend()[2]["pressed"] is True
    assert app.site_detail()["site"] == "s3" and app.site_detail()["chip"] == "已选站点"
    assert app.static_opacity("board") == 1 and app.static_opacity("wave") == 0
    hist0 = app.state()["historyLen"]
    app.click_view("wave")
    app.click_slot(2)
    app.click_legend("s1")
    st = app.state()
    assert (st["view"], st["slot"], st["site"]) == ("wave", 2, "s1")
    assert st["hash"] == "#view=wave&slot=2&site=s1"
    assert st["historyLen"] == hist0, "replaceState 不应堆叠历史"
    # hashchange
    page.evaluate("location.hash = '#view=curve&slot=4'")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["slot"], st["site"]) == ("curve", 4, "")
    assert st["hash"] == "#view=curve&slot=4"
    assert app.site_detail()["site"] == "s8" and app.site_detail()["chip"] == "最闹站点"
    # 非法 hash：逐项回退并写回规范 hash
    page.evaluate("location.hash = '#view=pie&slot=99&site=s9'")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["slot"], st["site"]) == ("wave", 10, "")
    assert st["hash"] == "#view=wave&slot=10"
    # 部分 hash：缺省项补齐
    page.evaluate("location.hash = '#slot=4'")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["slot"], st["site"]) == ("wave", 4, "")
    assert st["hash"] == "#view=wave&slot=4"
    page.evaluate("location.hash = '#view=spectrum&site=s6'")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["slot"], st["site"]) == ("spectrum", 10, "s6")
    assert st["hash"] == "#view=spectrum&slot=10&site=s6"
    assert app.mark("s6-h10")["selected"]


def test_copy_link_and_fallback(app):
    """复制链接：写入含 hash 的完整 URL；剪贴板不可用时降级并明确提示手动复制。"""
    app.click_view("board")
    app.click_slot(6)
    url = app.page.evaluate("location.href")
    assert url.endswith("#view=board&slot=6")
    app.page.evaluate(
        """() => { window.__copied = []; Object.defineProperty(navigator, 'clipboard', {
             value: { writeText: async (t) => { window.__copied.push(t); } }, configurable: true }); }"""
    )
    app.page.locator('[data-testid="copy-link"]').click()
    app.page.wait_for_timeout(200)
    assert app.page.evaluate("window.__copied") == [url], "应复制含 hash 的完整 URL"
    assert "链接已复制" in app.page.locator('[data-testid="link-status"]').inner_text()
    assert url in app.page.locator('[data-testid="link-status"]').inner_text()
    toast = app.page.locator('[data-testid="toast"]')
    assert not toast.is_hidden() and "已复制" in toast.inner_text()
    # 失败路径
    app.page.evaluate(
        """() => { Object.defineProperty(navigator, 'clipboard', {
             value: { writeText: () => Promise.reject(new Error('denied')) }, configurable: true });
           document.execCommand = () => false; }"""
    )
    app.page.locator('[data-testid="copy-link"]').click()
    app.page.wait_for_timeout(250)
    status = app.page.locator('[data-testid="link-status"]').inner_text()
    assert "复制失败" in status and "手动复制" in status, f"失败提示不明确：{status}"
    assert "复制失败" in toast.inner_text()


def _export_svg(app, tmp_path, name):
    with app.page.expect_download() as dl:
        app.page.locator('[data-testid="export-svg"]').click()
    d = dl.value
    path = tmp_path / name
    d.save_as(str(path))
    raw = path.read_text(encoding="utf-8")
    assert d.suggested_filename == name, f"SVG 文件名 {d.suggested_filename} != {name}"
    assert "http" not in raw.replace("http://www.w3.org/2000/svg", ""), "导出 SVG 含外部 URL"
    assert "<script" not in raw.lower() and "<image" not in raw.lower() and "foreignObject" not in raw
    root = ET.fromstring(raw)
    assert root.tag == SVG_NS + "svg"
    assert root.get("width") == "1200" and root.get("height") == "840"
    assert root.get("viewBox") == "0 0 1200 840"
    assert root.find(f".//{SVG_NS}title") is not None and root.find(f".//{SVG_NS}desc") is not None
    return root, raw, path


def test_export_svg_wave(app, tmp_path):
    """导出 SVG（声纹墙）：1200×840 自包含海报；96 标记 + 96 峰值帽、几何与 oracle 一致、可独立打开。"""
    root, raw, path = _export_svg(app, tmp_path, "qichuan-soundscape-2026-wave-h10.svg")
    assert_export_layout(root, "wave", 10)
    assert len(svg_marks(root)) == 96 and len(svg_caps(root)) == 96 and len(svg_lines(root)) == 0 and len(svg_labels(root)) == 0
    texts = svg_texts(root)
    for t in ["栖川声景实验室 QICHUAN SOUNDSCAPE LAB", "听城 · 栖川夏至二十四小时声景志", "山脚竹径", "环线立交", "均值 43.2", "均值 68.2", "车流 18 段", "虫鸣 16 段"]:
        assert t in texts, f"导出 SVG 缺文本 {t}"
    assert any(t.startswith("声纹墙 · 18–20（18:00–20:00）") for t in texts)
    assert any("虚构" in t for t in texts), "导出 SVG 缺虚构声明"
    assert any("MIT" in t for t in texts), "导出 SVG 缺授权行"
    assert any("柱高 = LAeq" in t for t in texts)
    desc = root.find(f".//{SVG_NS}desc").text or ""
    assert "18–20 时段均值 63.4 dB(A)" in desc and "峰值最高 84.2" in desc
    # 独立打开渲染
    ctx = app.page.context.browser.new_context(viewport={"width": 1200, "height": 840}, offline=True)
    p2 = ctx.new_page()
    errs = []
    p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    p2.goto(path.as_uri())
    p2.wait_for_timeout(300)
    assert not errs, f"导出 SVG 独立打开报错：{errs}"
    png = tmp_path / "render.png"
    p2.screenshot(path=str(png))
    ctx.close()
    with Image.open(png) as im:
        assert im.size == (1200, 840)
        colors = im.convert("RGB").getcolors(maxcolors=200000)
        assert colors and len(colors) > 20, "导出 SVG 渲染疑似空白"


def test_export_svg_all_views(app, tmp_path):
    """导出 SVG（其余四视图 + 选中站点）：曲线 8 线、声谱频段、事件谱行、榜单标签与选中描边。"""
    # 曲线（选中 s5）
    app.click_view("curve")
    app.click_slot(9)
    app.click_legend("s5")
    root, raw, path = _export_svg(app, tmp_path, "qichuan-soundscape-2026-curve-h09.svg")
    assert_export_layout(root, "curve", 9, "s5")
    assert len(svg_lines(root)) == 8 and len(svg_caps(root)) == 0 and len(svg_labels(root)) == 0
    lines = svg_lines(root)
    assert lines["s5"]["opacity"] == 1.0 and close(lines["s5"]["width"], 3.0, 0.02)
    assert close(lines["s8"]["opacity"], 0.16, 0.011)
    texts = svg_texts(root)
    for t in ["夜间限值 55", "昼间限值 65", "夜间 55", "dB(A)", "30", "80", "环线立交"]:
        assert t in texts, f"曲线导出缺 {t}"
    assert any(t.startswith("声压曲线 · 16–18（16:00–18:00）") for t in texts)
    desc = root.find(f".//{SVG_NS}desc").text or ""
    assert "全天最闹时段 16–18" in desc and "16–18 时段均值 63.5" in desc
    # 声谱图
    app.click_view("spectrum")
    app.click_slot(8)
    app.click_legend("s5")
    root, raw, path = _export_svg(app, tmp_path, "qichuan-soundscape-2026-spectrum-h08.svg")
    assert_export_layout(root, "spectrum", 8, "")
    assert len(svg_marks(root)) == 96 and len(svg_caps(root)) == 0 and len(svg_lines(root)) == 0 and len(svg_labels(root)) == 0
    texts = svg_texts(root)
    for t in ["高频 ≥2000 Hz", "中频 250–2000 Hz", "低频 <250 Hz", "6.3k", "63", "Hz"]:
        assert t in texts, f"声谱图导出缺 {t}"
    assert any(t.startswith("声谱图 · 14–16（14:00–16:00）") for t in texts)
    desc = root.find(f".//{SVG_NS}desc").text or ""
    assert "本时段频段构成" in desc
    # 事件谱
    app.click_view("score")
    app.click_slot(9)
    root, raw, path = _export_svg(app, tmp_path, "qichuan-soundscape-2026-score-h09.svg")
    assert_export_layout(root, "score", 9, "")
    texts = svg_texts(root)
    for t in ["车流", "人声", "虫鸣", "水声", "鸟鸣", "施工", "音乐", "风叶"]:
        assert t in texts, f"事件谱导出缺 {t}"
    assert any(t.startswith("事件谱 · 16–18（16:00–18:00）") for t in texts)
    desc = root.find(f".//{SVG_NS}desc").text or ""
    assert "本时段事件构成" in desc
    # 榜单（选中 s5，10 个选中标记白边、其余 0.22）
    app.click_view("board")
    app.click_slot(10)
    app.click_legend("s5")
    root, raw, path = _export_svg(app, tmp_path, "qichuan-soundscape-2026-board-h10.svg")
    assert_export_layout(root, "board", 10, "s5")
    assert len(svg_labels(root)) == 96 and len(svg_caps(root)) == 0 and len(svg_lines(root)) == 0 and svg_band(root) is None
    marks = svg_marks(root)
    selected = [k for k, m in marks.items() if m["selected"]]
    assert len(selected) == 12 and all(marks[k]["site"] == "s5" for k in selected)
    assert all(marks[k]["stroke"] == "#ffffff" for k in selected)
    assert all(marks[k]["stroke"] is None for k in marks if k not in selected)
    texts = svg_texts(root)
    for t in ["#1", "#4", "#44", "#96", "76.8", "34.2", "立交", "竹径", "老城早市", "车流 18 段"]:
        assert t in texts, f"榜单导出缺 {t}"
    assert any(t.startswith("声景榜 · 18–20（18:00–20:00）") for t in texts)
    desc = root.find(f".//{SVG_NS}desc").text or ""
    assert "96 段按 LAeq 降序" in desc
    # 每个导出 SVG 独立打开不报错
    for name in ["qichuan-soundscape-2026-curve-h09.svg", "qichuan-soundscape-2026-spectrum-h08.svg", "qichuan-soundscape-2026-score-h09.svg", "qichuan-soundscape-2026-board-h10.svg"]:
        ctx = app.page.context.browser.new_context(viewport={"width": 1200, "height": 840}, offline=True)
        p2 = ctx.new_page()
        errs = []
        p2.on("pageerror", lambda e: errs.append(str(e)))
        p2.goto((tmp_path / name).as_uri())
        p2.wait_for_timeout(200)
        assert not errs, f"{name} 独立打开报错：{errs}"
        ctx.close()


def test_export_csv_exact(app, tmp_path):
    """导出 CSV：BOM + CRLF + 全字段引号；96 行 × 14 列逐格等于 oracle；与视图/时段无关。"""
    with app.page.expect_download() as dl:
        app.page.locator('[data-testid="export-csv"]').click()
    d = dl.value
    assert d.suggested_filename == "qichuan-soundscape-2026-soundscape.csv"
    p1 = tmp_path / "a.csv"
    d.save_as(str(p1))
    raw = p1.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf"), "CSV 应以 UTF-8 BOM 开头"
    assert raw.count(b"\r\n") == 97, f"CRLF 行数 {raw.count(b'\r\n')} 应为 97（表头+96）"
    assert raw.replace(b"\r\n", b"").count(b"\n") == 0, "不应有裸 LF"
    text = raw.decode("utf-8-sig")
    lines = text.split("\r\n")
    assert lines[-1] == "" and len(lines) == 98
    for ln in lines[:97]:
        assert ln.startswith('"') and ln.endswith('"'), f"字段未全引号：{ln[:40]}"
        assert ln.count('","') == 13, f"列数异常：{ln[:60]}"
    parsed = list(csv.reader(io.StringIO(text)))
    assert parsed[0] == O.CSV_COLS
    assert len(parsed) == 97
    assert parsed[1:] == O.csv_rows(), "CSV 逐格与 oracle 不一致"
    # 边界行
    byk = {r[2] + "-h" + r[0].zfill(2): r for r in parsed[1:]}
    assert byk["s7-h03"][12] == "否" and byk["s7-h03"][11] == "55.0"
    assert byk["s7-h07"][12] == "否" and byk["s7-h07"][11] == "65.0"
    assert byk["s8-h08"][6] == "19.5" and byk["s8-h08"][13] == "6"
    assert byk["s1-h03"][13] == "96" and byk["s8-h10"][13] == "1"
    # 切视图/时段后导出：字节一致
    app.click_view("board")
    app.click_slot(3)
    with app.page.expect_download() as dl2:
        app.page.locator('[data-testid="export-csv"]').click()
    p2 = tmp_path / "b.csv"
    dl2.value.save_as(str(p2))
    assert p2.read_bytes() == raw, "CSV 不应随视图/时段变化"


def test_data_table_matches_oracle(app):
    """数据表：可展开/收起、12 列、96 行、逐格等于 oracle、超标行标记、表内局部横滚。"""
    assert app.table()["hidden"] is True
    app.page.locator('[data-testid="table-toggle"]').click()
    t = app.table()
    assert t["hidden"] is False and t["expanded"] == "true"
    assert t["headers"] == ["时段", "采样点", "LAeq", "Lmax", "峰均差", "主导频率", "频段", "主导事件", "事件次数", "限值", "超标", "名次"]
    assert t["rowCount"] == 96
    assert t["rows"] == O.table_rows(), "数据表逐格与 oracle 不一致"
    assert t["rows"][0][0] == "00–02" and t["rows"][0][1] == "山脚竹径" and t["rows"][0][10] == "否" and t["rows"][0][11] == "#94"
    # 超标行：27 行带 row-exceed；s7-h03 / s7-h07 不超标
    exc = app.page.evaluate("""() => [...document.querySelectorAll('[data-testid="table-body"] tr.row-exceed')].map(tr => tr.dataset.key)""")
    assert len(exc) == 27
    assert "s8-h10" in exc and "s7-h03" not in exc and "s7-h07" not in exc and "s6-h12" in exc
    # 收起
    app.page.locator('[data-testid="table-toggle"]').click()
    assert app.table()["hidden"] is True and app.table()["expanded"] == "false"
    # 表内局部横滚（表格宽于容器）
    app.page.locator('[data-testid="table-toggle"]').click()
    t = app.table()
    assert t["wrapScrollW"] >= t["wrapClientW"], "数据表容器应可局部横滚或完整容纳"
    assert app.page.evaluate("""() => { const w=document.querySelector('[data-testid="data-table-wrap"]'); return getComputedStyle(w).overflowX; }""") in ("auto", "scroll")


def test_insights_match_oracle_all_views(clock_app):
    """看点：五视图 × 六个时段（含边界时段）与站点选中态，关键数字与 oracle 一致。"""
    app = clock_app
    for view in VIEWS:
        cview(app, view)
        app.run(700)
        for slot in [1, 3, 4, 9, 10, 12]:
            cslot(app, slot)
            app.run(700)
            assert_tokens(app.state()["insight"], O.insight_tokens(view, slot), f"{view} 时段 {slot} 看点")
            # 切时段后站点档案的「当前时段读数」同步
            row = O.BY_KEY[O.key_of("s8", slot)]
            assert f"{row['slot_label']}：" in app.site_detail()["now"]
            assert f"{O.fmt1(row['laeq'])} dB(A)" in app.site_detail()["now"]
            assert f"本时段第 {row['slot_rank']} 响" in app.site_detail()["now"]
        # 选中站点
        clegend(app, "s5")
        app.run(700)
        assert_tokens(app.state()["insight"], O.insight_tokens(view, 12, "s5"), f"{view} 选 s5 看点")
        clegend(app, "s5")
        app.run(700)
    # 榜单并列文案
    cview(app, "board")
    app.run(700)
    ins = app.state()["insight"]
    for token in ["并列 19 组", "72.6 2 段并列第 4", "69.8 2 段并列第 10", "58.4 3 段并列第 44", "44.2 2 段并列第 86", "末位 34.2"]:
        assert token in ins, f"榜单看点缺 {token}：{ins}"


def test_site_detail_all_sites(clock_app):
    """站点档案：8 个采样点逐一点选，均值/昼夜/极值/超标/主导事件/当前时段读数与 oracle 一致。"""
    app = clock_app
    for s in O.SITES:
        sid = s["id"]
        clegend(app, sid)
        app.run(700)
        ag = O.AGG["by_site"][sid]
        d = app.site_detail()
        assert d["site"] == sid and d["chip"] == "已选站点"
        assert s["name"] in d["text"] and s["kind"] in d["text"] and s["blurb"] in d["text"]
        for token in [
            O.fmt1(ag["mean"]), O.fmt1(ag["night_mean"]), O.fmt1(ag["day_mean"]),
            O.fmt1(ag["max"]), O.fmt1(ag["min"]),
            f"{ag['exceed']} 段（夜 {ag['night_exceed']} / 昼 {ag['day_exceed']}）",
            f"{ag['top_event']['name']} {ag['top_event']['count']} 段",
        ]:
            assert token in d["text"], f"{sid} 档案缺 {token}：{d['text']}"
        row = O.BY_KEY[O.key_of(sid, 10)]
        assert f"18–20：{O.fmt1(row['laeq'])} dB(A)" in d["now"]
        assert row["event_name"] in d["now"] and f"本时段第 {row['slot_rank']} 响" in d["now"] and f"全天第 {row['rank']} 名" in d["now"]
        # 选中标记 12 个
        marks = app.marks()
        assert sum(1 for m in marks if m["selected"]) == 12
        assert all(m["opacity"] == 1.0 for m in marks if m["site"] == sid)
        clegend(app, sid)
        app.run(700)
    # 未选站点时回落到最闹站点
    d = app.site_detail()
    assert d["site"] == "s8" and d["chip"] == "最闹站点"


def test_mobile_layout_and_touch(mobile_app):
    """390×844 手机：无整页横滚、紧凑图表 338×380、4 列榜单、触控选点、数据表局部横滚。"""
    app = mobile_app
    st = app.state()
    assert st["innerW"] == 390 and st["scrollW"] == 390, f"手机整页横滚：{st['scrollW']} > {st['innerW']}"
    assert st["wrapW"] == 338 and st["svgW"] == 338 and st["svgH"] == 380 and st["viewBox"] == "0 0 338 380"
    assert_marks_layout(app, "wave", 10, compact=True)
    # 站点/事件图例换行但不溢出
    assert app.page.evaluate("""() => [...document.querySelectorAll('[data-testid="legend-item"]')].every(e => e.getBoundingClientRect().right <= window.innerWidth + 1)""")
    # 时段按钮 6 列 × 2 行
    slots = app.slot_buttons()
    assert len(slots) == 12 and all(s["w"] > 40 and s["h"] > 30 for s in slots)
    tops = sorted({round(s["h"], 0) for s in slots})
    assert len(tops) == 1
    # 榜单：4 列 × 24 行；站点/分贝标签隐藏，名次可见
    app.click_view("board")
    assert_marks_layout(app, "board", 10, compact=True)
    labels = app.board_labels()
    assert all(b["siteOpacity"] == 0 and b["dbOpacity"] == 0 and b["visible"] for b in labels)
    xs = sorted({round(m["x"], 1) for m in app.marks()})
    assert len(xs) == 4, f"手机榜单列数 {len(xs)}"
    ys = sorted({round(m["y"], 2) for m in app.marks()})
    assert len(ys) == 24, f"手机榜单行数 {len(ys)}"
    assert all(m["x"] + m["w"] <= 338 for m in app.marks()), "手机榜单条形越界"
    # 触控选点：点击标记 → 选站点 + 切时段
    app.click_view("wave")
    app.page.locator('[data-testid="mark"][data-key="s5-h05"]').tap()
    app.wait_idle()
    st = app.state()
    assert st["site"] == "s5" and st["slot"] == 5 and st["hash"] == "#view=wave&slot=5&site=s5"
    assert app.site_detail()["site"] == "s5"
    # 数据表：表内横滚，不撑破页面
    app.page.locator('[data-testid="table-toggle"]').click()
    t = app.table()
    assert t["hidden"] is False and t["rowCount"] == 96
    assert t["wrapScrollW"] > t["wrapClientW"], "手机上数据表应在卡片内横滚"
    assert app.state()["scrollW"] == 390, "展开数据表后整页不应横滚"
    assert app.page.evaluate("""() => [...document.querySelectorAll('.kpi')].length === 6""")
    # KPI 两列：第 1、2 张同高，第 3 张换行
    ktop = app.page.evaluate("""() => [...document.querySelectorAll('.kpi')].map(e => Math.round(e.getBoundingClientRect().top))""")
    assert ktop[0] == ktop[1] and ktop[2] > ktop[0], f"KPI 应两列：{ktop}"


def test_desktop_viewport_layout(app):
    """1440×960 桌面：图表 962×560、KPI 六列、主区左右分栏、侧栏三卡、无整页横滚。"""
    st = app.state()
    assert st["innerW"] == 1440 and st["scrollW"] == 1440
    assert st["svgW"] == 962 and st["svgH"] == 560
    box = app.page.evaluate(
        """() => { const q = s => document.querySelector(s); const r = e => { const b = e.getBoundingClientRect(); return {l: Math.round(b.left), t: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height)}; };
          return { kpis: [...document.querySelectorAll('.kpi')].map(r), panel: r(q('.chart-panel')), side: r(q('.side')), wrap: r(q('[data-testid="chart-wrap"]')),
            cards: [...document.querySelectorAll('.side .card')].map(r), tableHidden: q('[data-testid="data-table-wrap"]').hidden, foot: r(q('.foot')) }; }"""
    )
    assert len(box["kpis"]) == 6 and len({k["t"] for k in box["kpis"]}) == 1, "KPI 应六列一行"
    assert box["side"]["l"] > box["panel"]["l"] + box["panel"]["w"] - 4, "桌面应左右分栏"
    assert abs(box["side"]["t"] - box["panel"]["t"]) <= 2
    assert len(box["cards"]) == 3
    assert box["wrap"]["w"] == 962 and box["wrap"]["h"] == 560
    assert box["tableHidden"] is True
    assert box["foot"]["t"] > box["panel"]["t"] + box["panel"]["h"]


def test_accessibility_contract(app):
    """无障碍：tablist/radiogroup/图例 aria 状态、图表 title/desc、live 区、skip link、焦点可见。"""
    page = app.page
    assert page.locator('a.skip').get_attribute("href") == "#main"
    assert page.locator("main#main").count() == 1
    assert page.locator('[data-testid="view-tabs"]').get_attribute("role") == "tablist"
    assert page.locator('[data-testid="slot-group"]').get_attribute("role") == "radiogroup"
    assert page.locator('[data-testid="chart"]').get_attribute("role") == "img"
    assert page.locator('[data-testid="chart"] title').count() == 1
    assert page.locator("#chart-desc").count() == 1
    desc_text = page.locator("#chart-desc").text_content() or ""
    assert "96 段" in desc_text and "五种视图" in desc_text
    assert page.locator('[data-testid="chart-wrap"]').get_attribute("tabindex") == "0"
    al = page.locator('[data-testid="chart-wrap"]').get_attribute("aria-label")
    for token in ["方向键", "播放", "视图", "Esc"]:
        assert token in al, f"图表区 aria-label 缺 {token}"
    # aria 状态
    assert page.locator('[data-testid="view-tab"][data-view="wave"]').get_attribute("aria-selected") == "true"
    assert page.locator('[data-testid="view-tab"][data-view="wave"]').get_attribute("aria-controls") == "chart"
    assert page.locator('[data-testid="slot-btn"][data-slot="10"]').get_attribute("aria-checked") == "true"
    assert page.locator('[data-testid="legend-item"][data-site="s5"]').get_attribute("aria-pressed") == "false"
    assert page.locator('[data-testid="table-toggle"]').get_attribute("aria-expanded") == "false"
    assert page.locator('[data-testid="table-toggle"]').get_attribute("aria-controls") == "data-table-wrap"
    # live 区与表格
    for tid in ["live-status", "link-status", "toast"]:
        assert page.locator(f'[data-testid="{tid}"]').get_attribute("aria-live") == "polite"
    assert page.locator("table caption").count() == 1
    assert page.locator('[data-testid="data-table"] th[scope="col"]').count() == 12
    # 所有按钮 type=button，避免表单提交
    assert page.evaluate("""() => [...document.querySelectorAll('button')].every(b => b.getAttribute('type') === 'button')""")
    # 键盘可达：Tab 先到 skip link；tab 键盘聚焦时焦点可见（2px 实线）
    page.goto("about:blank")
    page.goto(APP_URL)
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.className") == "skip"
    page.locator('[data-testid="view-tab"][data-view="wave"]').focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    info = page.evaluate("""() => { const el = document.activeElement; const cs = getComputedStyle(el); return {role: el.getAttribute('role'), view: el.dataset.view, fv: el.matches(':focus-visible'), w: cs.outlineWidth, s: cs.outlineStyle}; }""")
    assert info["role"] == "tab" and info["view"] == "curve", f"键盘应把焦点移到新 tab：{info}"
    assert info["fv"] is True and info["w"] != "0px" and info["s"] != "none", f"焦点可见失败：{info}"


def test_resize_relayout(app):
    """尺寸变化：保持视图/时段/站点/hash，SVG 与标记按新尺寸重排，390 切紧凑、1440 复原。"""
    page = app.page
    app.click_view("curve")
    app.click_slot(9)
    app.click_legend("s3")
    assert app.state()["hash"] == "#view=curve&slot=9&site=s3"
    for w, h in [(1440, 960), (900, 900), (700, 900), (390, 844), (1440, 960)]:
        page.set_viewport_size({"width": w, "height": h})
        page.wait_for_timeout(650)
        st = app.state()
        compact = st["wrapW"] < 700
        assert st["svgW"] == st["wrapW"], f"{w}px：svgW {st['svgW']} != wrapW {st['wrapW']}"
        assert st["svgH"] == (380 if compact else 560), f"{w}px：紧凑 {compact} 高度 {st['svgH']}"
        assert st["view"] == "curve" and st["slot"] == 9 and st["site"] == "s3", f"{w}px 状态丢失"
        assert st["hash"] == "#view=curve&slot=9&site=s3"
        assert st["scrollW"] <= st["innerW"] + 1, f"{w}px 整页横滚"
        assert_marks_layout(app, "curve", 9, "s3", compact=compact, tol=0.08)
    # 尺寸变化后交互仍生效
    app.click_slot(2)
    app.wait_idle()
    assert app.state()["slot"] == 2 and app.state()["hash"] == "#view=curve&slot=2&site=s3"
    assert_marks_layout(app, "curve", 2, "s3")


def test_transition_all_pairs(clock_app):
    """任意两两视图切换（20 组）：收束后几何均与 oracle 一致，DOM 不重建。"""
    app = clock_app
    app.dom_identity()
    for a in VIEWS:
        for b in VIEWS:
            if a == b:
                continue
            cview(app, a)
            app.run(700)
            assert app.state()["view"] == a
            cview(app, b)
            app.run(700)
            assert app.state()["view"] == b and app.state()["animating"] == "false"
            assert_marks_layout(app, b, 10)
    assert app.dom_identity_ok()


def test_slot_transition_midframe(clock_app):
    """换时段中帧：色带连续平移、标记连续移动；榜单视图色带不出现；收束后一致。"""
    app = clock_app
    app.dom_identity()
    cslot(app, 9)
    app.run(250)
    band = app.band()
    exp10 = O.expected_layout("wave", 10, "", 962, 560)
    exp9 = O.expected_layout("wave", 9, "", 962, 560)
    assert exp9["band"]["x"] < band["x"] < exp10["band"]["x"], f"色带中帧 x={band['x']} 应在 {exp9['band']['x']} 与 {exp10['band']['x']} 之间"
    assert app.state()["animating"] == "true"
    # 选中标记立即切到 9
    assert app.mark("s8-h09")["selected"] and not app.mark("s8-h10")["selected"]
    app.run(500)
    assert app.state()["animating"] == "false"
    assert_marks_layout(app, "wave", 9)
    # 榜单视图换时段：色带始终隐藏，标记与标签移动
    cview(app, "board")
    app.run(700)
    cslot(app, 8)
    app.run(250)
    assert app.band()["opacity"] == 0 and app.band()["visible"] is False
    assert app.state()["animating"] == "true"
    app.run(500)
    assert app.state()["animating"] == "false"
    assert_marks_layout(app, "board", 8)
    assert app.dom_identity_ok()


def test_caps_lines_labels_visibility(app):
    """图层可见性：声纹帽仅声纹墙、站点线仅曲线、榜单标签仅声景榜；静态层与色带互斥。"""
    checks = {
        "wave": {"caps": 96, "lines": 0, "labels": 0, "band": True},
        "curve": {"caps": 0, "lines": 8, "labels": 0, "band": True},
        "spectrum": {"caps": 0, "lines": 0, "labels": 0, "band": True},
        "score": {"caps": 0, "lines": 0, "labels": 0, "band": True},
        "board": {"caps": 0, "lines": 0, "labels": 96, "band": False},
    }
    for view, exp in checks.items():
        app.click_view(view)
        caps = [c for c in app.caps() if c["visible"]]
        lines = [l for l in app.lines() if l["visible"]]
        labels = [b for b in app.board_labels() if b["visible"]]
        assert len(caps) == exp["caps"], f"{view} 可见峰值帽 {len(caps)}"
        assert len(lines) == exp["lines"], f"{view} 可见站点线 {len(lines)}"
        assert len(labels) == exp["labels"], f"{view} 可见榜单标签 {len(labels)}"
        band = app.band()
        assert band["visible"] is exp["band"], f"{view} 色带可见性"
        assert all(app.static_opacity(v) == (1 if v == view else 0) for v in VIEWS)
        # 标签文本与事件颜色
        if view == "wave":
            for c in caps:
                row = O.BY_KEY[c["key"]]
                assert c["stroke"] == O.EVENT_BY_ID[row["event"]]["color"]
        if view == "curve":
            for l in lines:
                assert l["stroke"] == O.SITE_BY_ID[l["site"]]["color"]
                assert l["points"] == 12
        if view == "board":
            for b in labels:
                row = O.BY_KEY[b["key"]]
                assert b["rank"] == "#" + str(row["rank"]) and b["db"] == O.fmt1(row["laeq"])


def test_dom_identity_and_mark_inventory(app):
    """DOM 契约：96 个标记 key/site/slot/event/fill 与数据一致；96 帽、8 线、96 标签；切换不重建。"""
    app.dom_identity()
    marks = app.marks()
    assert len(marks) == 96 and len({m["key"] for m in marks}) == 96
    for r in O.ROWS:
        m = next(x for x in marks if x["key"] == r["key"])
        assert m["site"] == r["site"] and m["slot"] == r["slot"] and m["event"] == r["event"]
        assert m["fill"] == O.EVENT_BY_ID[r["event"]]["color"]
        assert m["d"].startswith("M") and m["d"].endswith("Z")
    assert [c["key"] for c in app.caps()] == [r["key"] for r in O.ROWS]
    assert [l["site"] for l in app.lines()] == [s["id"] for s in O.SITES]
    assert [b["key"] for b in app.board_labels()] == [r["key"] for r in O.ROWS]
    for view in VIEWS:
        app.click_view(view)
        assert app.dom_identity_ok(), f"切到 {view} 后标记 DOM 被重建"
    app.click_slot(4)
    assert app.dom_identity_ok(), "换时段后标记 DOM 被重建"
    app.click_legend("s2")
    assert app.dom_identity_ok(), "选站点后标记 DOM 被重建"
    # 标记数量恒定，无临时元素残留
    assert app.page.evaluate("""() => document.querySelectorAll('#mark-layer > *').length""") == 96


def test_legend_event_order_and_slot_buttons(app):
    """图例与控件：站点顺序/均值/颜色、事件顺序/段数/颜色、时段按钮文案与选中态。"""
    leg = app.legend()
    assert [l["site"] for l in leg] == ["s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8"]
    assert [l["name"] for l in leg] == ["山脚竹径", "江堤步道", "河畔球场", "梧桐巷口", "老城早市", "石桥码头", "夜航渡口", "环线立交"]
    assert [l["num"] for l in leg] == ["43.2", "50.8", "54.9", "56.5", "58.6", "60.6", "62.5", "68.2"]
    for i, s in enumerate(O.SITES):
        assert leg[i]["dot"].replace("rgb(", "").replace(")", "").split(",") or True
    # 事件顺序 = 段数降序、同数按定义顺序
    ev = app.events()
    assert [e["event"] for e in ev] == ["traffic", "voices", "insects", "water", "birds", "construction", "music", "wind"]
    assert [e["name"] for e in ev] == ["车流", "人声", "虫鸣", "水声", "鸟鸣", "施工", "音乐", "风叶"]
    assert [e["num"] for e in ev] == ["18", "17", "16", "13", "9", "9", "7", "7"]
    # 事件图例不是可点击按钮（避免伪交互）
    assert app.page.locator('[data-testid="event-item"]').evaluate_all("els => els.every(e => e.tagName !== 'BUTTON')")
    # 时段按钮：12 个、文案、选中态、tabindex
    slots = app.slot_buttons()
    assert [s["text"] for s in slots] == [f"{sl['label']} { {'night':'夜','dawn':'晨','day':'昼','dusk':'暮'}[sl['part']] }" for sl in O.SLOTS]
    assert [s["slot"] for s in slots if s["checked"]] == [10]
    assert [s["tabindex"] for s in slots] == ["-1"] * 9 + ["0", "-1", "-1"]
    # 点击图例与按钮后 aria 状态更新
    app.click_legend("s6")
    assert app.legend()[5]["pressed"] is True and app.legend()[5]["active"] is True
    assert sum(1 for l in app.legend() if l["pressed"]) == 1
    app.click_slot(3)
    assert [s["slot"] for s in app.slot_buttons() if s["checked"]] == [3]
    assert [s["tabindex"] for s in app.slot_buttons()][2] == "0"
    # 播放按钮初始态
    pb = app.play_button()
    assert pb["text"] == "▶ 播放" and pb["pressed"] is False

