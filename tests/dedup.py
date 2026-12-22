#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三方复核入口：三列指纹 + 逐文件 SHA-256 去重核对（一条命令给结论）。

用法（包根）：
    python tests/dedup.py --others ../clawhunt-12269 ../clawhunt-12278 ...
    python tests/dedup.py --others ../clawhunt-* --out evidence/dedup.txt
    python tests/dedup.py --self          # 只输出本包三列指纹（fresh clone 无同批目录时）

判定：本包 brief/data/key 三列指纹与任一对照包相同，或任一文件逐字节相同 → 退出 1；否则打印「0 个相同」并退出 0。
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import identify as ID  # noqa: E402

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "tmp"}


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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--others", nargs="*", default=[])
    ap.add_argument("--out", default="")
    ap.add_argument("--self", action="store_true")
    args = ap.parse_args()

    mine = ID.identify(ROOT)
    lines = [
        "# 第三方复核：三列指纹 + 逐文件 SHA-256 去重核对",
        f"本包：{ROOT.name}",
        f"brief = {mine['brief']}",
        f"data  = {mine['data']}",
        f"key   = {mine['key']}",
        "",
    ]
    others = [] if args.self else [Path(o) for o in args.others]
    if not others and not args.self:
        # 自动发现同批题包（deliveries/clawhunt-*），排除自身
        others = sorted(p for p in ROOT.parent.glob("clawhunt-*") if p.is_dir() and p.resolve() != ROOT)
    if not others:
        lines += ["未发现同批题包目录；仅输出本包指纹。", "结论：本包三列指纹已输出；跨包比对需传入 --others <dir> 或与同批题包同目录。"]
        text = "\n".join(lines) + "\n"
        if args.out:
            (ROOT / args.out).write_bytes(text.encode("utf-8"))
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
        try:
            theirs = ID.identify(other)
        except ValueError as e:
            lines.append(f"- {other.name}：结构不同，跳过三列指纹（{e}）")
            theirs = None
        same_fp = []
        if theirs:
            same_fp = [k for k in ("brief", "data", "key") if theirs[k] == mine[k]]
        other_files = collect(other)
        same_files = sorted(f for f, h in my_files.items() if other_files.get(f) == h)
        bad += len(same_fp) + len(same_files)
        lines.append(f"- {other.name}：指纹相同 {same_fp or '无'}；逐字节相同 {len(same_files)} 个" + (f"（{same_files[:3]}）" if same_files else ""))
    lines += ["", f"结论：合计命中 {bad} 处（三列指纹相同或逐字节相同均计入）。"]
    if bad == 0:
        lines.append("判定：0 个相同（三列指纹无相同、逐字节相同 0 个）——与同批题包不重复。")
    text = "\n".join(lines) + "\n"
    if args.out:
        (ROOT / args.out).write_bytes(text.encode("utf-8"))
    print(text)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
