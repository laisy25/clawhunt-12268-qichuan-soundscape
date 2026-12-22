#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三方复核入口：三列指纹 + 逐文件 SHA-256 去重核对（一条命令给结论）。

用法（包根）：
    python tests/dedup.py --others ../clawhunt-12269 ../clawhunt-12278 ...
    python tests/dedup.py --others ../clawhunt-* --out evidence/dedup.txt --matrix evidence/dedup-matrix.csv
    python tests/dedup.py --self          # 只输出本包三列指纹（fresh clone 无同批目录时）

口径（跨题包可复算）：
  brief = SHA-256(brief.md)
  data  = SHA-256(input/data/ 下全部文件按相对路径排序后逐字节拼接)
  key   = SHA-256(brief hex + data hex)
判定：本包 brief/data/key 与任一对照包相同，或任一文件逐字节相同 → 退出 1；否则打印「0 个相同」并退出 0。
矩阵（--matrix）：逐包一行，列出题号、目录、场景/选题、视图家族、三列指纹、逐字节相同数、判定、数据来源。
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "tmp"}

# 同批（ClawHunt B1 / 同系列）已知选题与视图家族；未列出的目录按「其他批次/未分类」记录，不臆测内容。
KNOWN = {
    "clawhunt-12267": ("北岭风电场运行解剖（风机 × 12 月）", "机位 / 风玫瑰 / 功率曲线 / 检修窗口 / 尾流热力"),
    "clawhunt-12268": ("栖川夏至 24 小时声景（8 采样点 × 12 时段）", "声纹墙 / 声压曲线 / 声谱图 / 事件谱 / 声景榜"),
    "clawhunt-12269": ("青梧九镇宜居指数（9 镇 × 12 指标）", "舆图 / 雷达 / 瀑布 / 弦图 / 体检单"),
    "clawhunt-12271": ("云岭天文台变星监测（8 星 × 12 观测夜）", "光变 / 相位 / 色等 / 视宁 / 观测历"),
    "clawhunt-12272": ("澄川精酿啤酒节（8 酒厂 × 12 月）", "酒单墙 / 色阶带 / 配方三角 / 六轴场 / 盲评场"),
    "clawhunt-12274": ("岚城轨交线网运行图鉴（8 线 × 12 站序）", "线网图 / 断面负荷 / 通勤冲积 / 潮汐差 / 满载榜"),
    "clawhunt-12275": ("青岚八窑柴烧档案（8 窑 × 12 窑次）", "窑膛 / 窑火 / 窑期 / 窑温 / 成色"),
    "clawhunt-12277": ("鹭湾潮汐年鉴（6 站 × 12 月）", "年轮 / 潮线 / 潮历 / 潮位 / 温潮"),
    "clawhunt-12278": ("2026 春节档票房解剖（8 片 × 7 天）", "日榜 / 走势 / 份额 / 价座 / 名次"),
}


def collect(root: Path):
    out = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        out[str(rel).replace("\\", "/")] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def fingerprint(root: Path):
    root = Path(root)
    brief = root / "brief.md"
    data_dir = root / "input" / "data"
    files = sorted(p for p in data_dir.rglob("*") if p.is_file()) if data_dir.is_dir() else []
    b = hashlib.sha256(brief.read_bytes()).hexdigest() if brief.is_file() else ""
    d = hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest() if files else ""
    k = hashlib.sha256((b + d).encode("ascii")).hexdigest() if (b and d) else ""
    return {"brief": b, "data": d, "key": k}


def task_id_of(name: str) -> str:
    return name.replace("clawhunt-", "") if name.startswith("clawhunt-") else name


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--others", nargs="*", default=[])
    ap.add_argument("--out", default="")
    ap.add_argument("--matrix", default="")
    ap.add_argument("--self", action="store_true")
    args = ap.parse_args()

    mine = fingerprint(ROOT)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [
        "# 第三方复核：三列指纹 + 逐文件 SHA-256 去重核对",
        f"生成时间（UTC）：{now}",
        f"本包：{ROOT.name}",
        f"brief = {mine['brief']}",
        f"data  = {mine['data']}",
        f"key   = {mine['key']}",
        "范围：deliveries/ 下同批题包目录（排除本包）；来源：本地同批交付副本，题号取自目录名；不抓取网络。",
        "口径：brief=SHA-256(brief.md)；data=SHA-256(input/data/ 全部文件按路径排序拼接)；key=SHA-256(brief+data)；任一相同即判重复。",
        "",
    ]
    others = [] if args.self else [Path(o) for o in args.others]
    if not others and not args.self:
        others = sorted(p for p in ROOT.parent.glob("clawhunt-*") if p.is_dir() and p.resolve() != ROOT)
    matrix = [{
        "题号": task_id_of(ROOT.name),
        "目录": ROOT.name,
        "场景/选题": KNOWN.get(ROOT.name, ("", ""))[0],
        "视图家族": KNOWN.get(ROOT.name, ("", ""))[1],
        "brief_sha256": mine["brief"],
        "data_sha256": mine["data"],
        "key_sha256": mine["key"],
        "逐字节相同文件数": "0",
        "指纹相同": "—",
        "判定": "本包",
        "数据获取方式": "本仓库（题包根）",
    }]
    if not others:
        lines += ["未发现同批题包目录；仅输出本包指纹。", "结论：本包三列指纹已输出；跨包比对需传入 --others <dir> 或与同批题包同目录。"]
        text = "\n".join(lines) + "\n"
        if args.out:
            (ROOT / args.out).write_bytes(text.encode("utf-8"))
        if args.matrix:
            _write_matrix(args.matrix, matrix)
        print(text)
        return 0

    my_files = collect(ROOT)
    bad = 0
    lines.append(f"对照包 {len(others)} 个；本包 {len(my_files)} 个文件（排除 .git/缓存/tmp）。")
    lines.append("")
    for other in others:
        other = other if other.is_absolute() else (ROOT / other)
        if not other.is_dir():
            lines.append(f"- {other}：目录不存在，跳过")
            continue
        name = other.name
        scenario, views = KNOWN.get(name, ("其他批次 / 未分类（非本系列）", "未分类"))
        theirs = fingerprint(other)
        same_fp = [k for k in ("brief", "data", "key") if theirs[k] and theirs[k] == mine[k]]
        other_files = collect(other)
        same_files = sorted(f for f, h in my_files.items() if other_files.get(f) == h)
        bad += len(same_fp) + len(same_files)
        lines.append(f"- {name}：指纹相同 {same_fp or '无'}；逐字节相同 {len(same_files)} 个" + (f"（{same_files[:3]}）" if same_files else ""))
        matrix.append({
            "题号": task_id_of(name),
            "目录": name,
            "场景/选题": scenario,
            "视图家族": views,
            "brief_sha256": theirs["brief"],
            "data_sha256": theirs["data"],
            "key_sha256": theirs["key"],
            "逐字节相同文件数": len(same_files),
            "指纹相同": "无" if not same_fp else ",".join(same_fp),
            "判定": "不重复" if not same_fp and not same_files else "需复核",
            "数据获取方式": "deliveries/ 本地同批副本（题号取自目录名）",
        })
    lines += ["", f"结论：合计命中 {bad} 处（三列指纹相同或逐字节相同均计入）。"]
    if bad == 0:
        lines.append("判定：0 个相同（三列指纹无相同、逐字节相同 0 个）——与同批题包不重复。")
    text = "\n".join(lines) + "\n"
    if args.out:
        (ROOT / args.out).write_bytes(text.encode("utf-8"))
    if args.matrix:
        _write_matrix(args.matrix, matrix)
    print(text)
    return 0 if bad == 0 else 1


def _write_matrix(path, matrix):
    cols = ["题号", "目录", "场景/选题", "视图家族", "brief_sha256", "data_sha256", "key_sha256", "逐字节相同文件数", "指纹相同", "判定", "数据获取方式"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    for row in matrix:
        w.writerow(row)
    (ROOT / path).write_bytes(buf.getvalue().encode("utf-8"))


if __name__ == "__main__":
    sys.exit(main())
