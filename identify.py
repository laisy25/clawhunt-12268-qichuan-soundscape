"""题目指纹：从 brief.md 与 input/data/ 计算三列 SHA-256；可传入其他同结构题包核对精确重复。

口径（可跨题包复算）：
  brief = SHA-256(brief.md)
  data  = SHA-256(input/data/ 下全部文件按相对路径排序后逐字节拼接)
  key   = SHA-256(brief hex + data hex)
任一列相同即判重复；缺少 brief.md 或 input/data/ 的旧题包会被判「结构不匹配，跳过」。

用法：
    python identify.py                 # 输出本包 brief / data / key 三列 SHA-256
    python identify.py ../另一题包     # 若 brief / data / key 有相同项，打印匹配并退出 1
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def identify(root):
    root = Path(root)
    brief = root / "brief.md"
    data_dir = root / "input" / "data"
    files = sorted(p for p in data_dir.rglob("*") if p.is_file()) if data_dir.is_dir() else []
    if not brief.is_file() or not files:
        raise ValueError("需要 brief.md 与 input/data/ 下的原始数据文件")
    b = hashlib.sha256(brief.read_bytes()).hexdigest()
    d = hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest()
    k = hashlib.sha256((b + d).encode("ascii")).hexdigest()
    return {"brief": b, "data": d, "key": k}


if __name__ == "__main__":
    current = identify(ROOT)
    print(json.dumps(current, indent=2, ensure_ascii=False))
    bad = False
    for other in sys.argv[1:]:
        try:
            found = identify(Path(other))
        except ValueError as e:
            print(other, "结构不匹配，跳过：", e)
            continue
        same = [k for k in current if current[k] == found[k]]
        print(other, "匹配 " + ", ".join(same) if same else "原始文件没有相同指纹")
        if same:
            bad = True
    if bad:
        sys.exit(1)
