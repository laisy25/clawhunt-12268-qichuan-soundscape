#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计稿（目标参考图）生成与校验：用 Chromium 打开参考成品默认态截图。

用法（包根，需 Playwright + Chromium）：
    python input/design/make_design.py            # 重建 design-desktop.png / design-mobile.png
    python input/design/make_design.py --check    # 校验设计稿与参考成品默认视图逐字节一致

设计稿是给做题者的「目标参考图」：1440×960 桌面首屏与 390×844 手机首屏；
配色/字体/布局/动效 token 见 tokens.json 与 design-notes.md。
"""
from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
REF = (ROOT / "reference" / "index.html").as_uri()
DESIGN = ROOT / "input" / "design"


def shot(browser, viewport, mobile=False):
    opts = {"viewport": viewport, "offline": True}
    if mobile:
        opts.update({"is_mobile": True, "has_touch": True, "device_scale_factor": 1})
    ctx = browser.new_context(**opts)
    page = ctx.new_page()
    page.goto(REF)
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.wait_for_timeout(500)
    data = page.screenshot(full_page=False)
    ctx.close()
    return data


def main() -> int:
    check = "--check" in sys.argv
    DESIGN.mkdir(parents=True, exist_ok=True)
    targets = [
        ("design-desktop.png", {"width": 1440, "height": 960}, False),
        ("design-mobile.png", {"width": 390, "height": 844}, True),
    ]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        ok = 0
        bad = []
        for name, vp, mobile in targets:
            data = shot(browser, vp, mobile)
            path = DESIGN / name
            if check:
                if path.is_file() and path.read_bytes() == data:
                    ok += 1
                else:
                    bad.append(name)
            else:
                path.write_bytes(data)
                print(f"[ok] input/design/{name}（{len(data)} 字节）")
        browser.close()
    if check:
        if bad:
            print(f"[fail] 设计稿与参考成品默认视图不一致：{bad}；请重跑 python input/design/make_design.py")
            return 1
        print(f"[ok] 设计稿与参考成品默认视图逐字节一致（{ok} 个文件）")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
