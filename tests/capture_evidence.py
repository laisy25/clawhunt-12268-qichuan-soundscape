#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重建 evidence/ 中的截图、导出样例与指纹。

用法（包根，需 Playwright + Chromium）：
    python tests/capture_evidence.py

产物：
    evidence/desktop-{wave,curve,spectrum,score,board}.png、desktop-wave-slot9.png、desktop-curve-s5.png、desktop-board-s5.png
    evidence/mobile-{wave,board,score}-full.png
    evidence/export-{wave-h10,curve-h09,spectrum-h08,score-h09,board-h10}.svg、export-sample.csv
    evidence/export-{wave,board}-render.png
    evidence/identify.txt

不重建：evidence/tests.txt（pytest 实跑输出）、evidence/cross-check.txt（cross_check.py）、
evidence/MANIFEST.sha256（manifest.py）、evidence/summary.md（人工汇总）、evidence/oracle.txt（dump_oracle.py）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
REF = (ROOT / "reference" / "index.html").as_uri()
EV = ROOT / "evidence"
sys.path.insert(0, str(ROOT))
import identify as ID  # noqa: E402

DESKTOP_SHOTS = [
    ("desktop-wave.png", "wave", 10, ""),
    ("desktop-curve.png", "curve", 10, ""),
    ("desktop-spectrum.png", "spectrum", 10, ""),
    ("desktop-score.png", "score", 10, ""),
    ("desktop-board.png", "board", 10, ""),
    ("desktop-wave-slot9.png", "wave", 9, ""),
    ("desktop-curve-s5.png", "curve", 10, "s5"),
    ("desktop-board-s5.png", "board", 10, "s5"),
]
EXPORTS = [
    ("export-wave-h10.svg", "wave", 10, ""),
    ("export-curve-h09.svg", "curve", 9, ""),
    ("export-spectrum-h08.svg", "spectrum", 8, ""),
    ("export-score-h09.svg", "score", 9, ""),
    ("export-board-h10.svg", "board", 10, ""),
]


def open_app(browser, **opts):
    ctx = browser.new_context(offline=True, accept_downloads=True, **opts)
    page = ctx.new_page()
    page.goto(REF)
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.wait_for_timeout(400)
    return ctx, page


def goto_state(page, view, slot, site=""):
    page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
    page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=8000)
    page.locator(f'[data-testid="slot-btn"][data-slot="{slot}"]').click()
    page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=8000)
    cur = page.evaluate("document.body.dataset.site")
    if cur != site:
        if site:
            page.locator(f'[data-testid="legend-item"][data-site="{site}"]').click()
        else:
            page.locator(f'[data-testid="legend-item"][data-site="{cur}"]').click()
        page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=8000)
    page.wait_for_timeout(220)


def main() -> int:
    EV.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        # 1) 桌面五视图 + 换时段 + 选站点
        ctx, page = open_app(browser, viewport={"width": 1440, "height": 960})
        for name, view, slot, site in DESKTOP_SHOTS:
            goto_state(page, view, slot, site)
            page.screenshot(path=str(EV / name), full_page=False)
            print(f"[ok] evidence/{name}")
        ctx.close()

        # 2) 手机全页
        for name, view in [("mobile-wave-full.png", "wave"), ("mobile-board-full.png", "board"), ("mobile-score-full.png", "score")]:
            ctx, page = open_app(browser, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
            if view != "wave":
                page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
                page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=8000)
                page.wait_for_timeout(250)
            page.screenshot(path=str(EV / name), full_page=True)
            print(f"[ok] evidence/{name}")
            ctx.close()

        # 3) 导出：SVG（5 视图）+ CSV
        ctx, page = open_app(browser, viewport={"width": 1440, "height": 960})
        for name, view, slot, site in EXPORTS:
            goto_state(page, view, slot, site)
            with page.expect_download() as dl:
                page.locator('[data-testid="export-svg"]').click()
            dl.value.save_as(str(EV / name))
            print(f"[ok] evidence/{name}（{dl.value.suggested_filename}）")
        with page.expect_download() as dl:
            page.locator('[data-testid="export-csv"]').click()
        dl.value.save_as(str(EV / "export-sample.csv"))
        print(f"[ok] evidence/export-sample.csv（{dl.value.suggested_filename}）")
        ctx.close()

        # 4) 渲染导出的 SVG 海报（1200×840）
        ctx = browser.new_context(viewport={"width": 1200, "height": 840}, offline=True)
        page = ctx.new_page()
        for src, dst in [("export-wave-h10.svg", "export-wave-render.png"), ("export-board-h10.svg", "export-board-render.png")]:
            page.goto((EV / src).as_uri())
            page.wait_for_timeout(350)
            page.screenshot(path=str(EV / dst), full_page=False)
            print(f"[ok] evidence/{dst}")
        ctx.close()
        browser.close()

    # 5) 指纹
    ident = ID.identify(ROOT)
    (EV / "identify.txt").write_bytes((json.dumps(ident, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print("[ok] evidence/identify.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
