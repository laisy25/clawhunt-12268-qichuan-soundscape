# -*- coding: utf-8 -*-
"""Playwright 夹具与页面读取助手。

约定：
  - 页面通过 file:// 打开 reference/index.html，浏览器上下文 offline=True，禁止网络。
  - 每个测试结束断言未出现 console.error / pageerror（导出、复制失败等预期路径也不产生错误）。
  - 动画与播放相关测试使用 Playwright Clock（install → run_for），不依赖真实等待，避免抖动。
"""
from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APP_URL = (ROOT / "reference" / "index.html").as_uri()


class App:
    def __init__(self, page, errors, clock=False):
        self.page = page
        self.errors = errors
        self.clock = clock

    # ---------- 导航 ----------
    def goto(self, hash_=""):
        self.page.goto(APP_URL + hash_)
        self.page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
        return self

    def run(self, ms):
        assert self.clock, "run() 只用于 clock 夹具"
        self.page.clock.run_for(ms)
        return self

    def wait_idle(self, timeout=8000):
        self.page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=timeout)
        return self

    def click_view(self, view, wait=True):
        self.page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
        if wait:
            self.wait_idle()
        return self

    def click_slot(self, slot, wait=True):
        self.page.locator(f'[data-testid="slot-btn"][data-slot="{slot}"]').click()
        if wait:
            self.wait_idle()
        return self

    def click_legend(self, site, wait=True):
        self.page.locator(f'[data-testid="legend-item"][data-site="{site}"]').click()
        if wait:
            self.wait_idle()
        return self

    # ---------- 读取 ----------
    def state(self):
        return self.page.evaluate(
            """() => {
              const b = document.body;
              const q = (s) => document.querySelector(s);
              return {
                ready: b.dataset.ready, view: b.dataset.view, slot: Number(b.dataset.slot), site: b.dataset.site,
                animating: b.dataset.animating, playing: b.dataset.playing, reduced: b.dataset.reduced,
                hash: location.hash, title: q('[data-testid="chart-title"]').textContent,
                subtitle: q('[data-testid="view-subtitle"]').textContent,
                eyebrow: q('[data-testid="view-eyebrow"]').textContent,
                hint: q('[data-testid="view-hint"]').textContent,
                insight: q('[data-testid="insight"]').textContent,
                live: q('[data-testid="live-status"]').textContent,
                chartDesc: q('#chart-desc').textContent,
                scrollW: document.documentElement.scrollWidth,
                innerW: window.innerWidth,
                scrollH: document.documentElement.scrollHeight,
                svgW: Number(q('#chart').getAttribute('width')),
                svgH: Number(q('#chart').getAttribute('height')),
                viewBox: q('#chart').getAttribute('viewBox'),
                wrapW: Math.round(q('[data-testid="chart-wrap"]').clientWidth),
                historyLen: history.length,
                linkStatus: q('[data-testid="link-status"]').textContent,
              };
            }"""
        )

    def marks(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="mark"]')].map(m => ({
              key: m.dataset.key, site: m.dataset.site, slot: Number(m.dataset.slot), event: m.dataset.event,
              x: Number(m.dataset.x), y: Number(m.dataset.y), w: Number(m.dataset.w), h: Number(m.dataset.h),
              r: Number(m.dataset.r), cx: Number(m.dataset.cx), cy: Number(m.dataset.cy),
              opacity: Number(m.dataset.opacity), visible: m.dataset.visible === 'true',
              selected: m.dataset.selected === 'true', stroke: m.getAttribute('stroke'),
              strokeWidth: Number(m.getAttribute('stroke-width')), fill: m.getAttribute('fill'), d: m.getAttribute('d'),
            }))"""
        )

    def mark(self, key):
        for m in self.marks():
            if m["key"] == key:
                return m
        raise AssertionError(f"找不到标记 {key}")

    def visible_keys(self):
        return [m["key"] for m in self.marks() if m["visible"]]

    def caps(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="peak-cap"]')].map(c => ({
              key: c.dataset.key, opacity: Number(c.dataset.opacity), visible: c.dataset.visible === 'true',
              d: c.getAttribute('d'), stroke: c.getAttribute('stroke'),
            }))"""
        )

    def cap(self, key):
        for c in self.caps():
            if c["key"] == key:
                return c
        raise AssertionError(f"找不到峰值帽 {key}")

    def lines(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="site-line"]')].map(l => ({
              site: l.dataset.site, points: Number(l.dataset.points), visible: l.dataset.visible === 'true',
              opacity: Number(l.dataset.opacity), width: Number(l.dataset.width), stroke: l.getAttribute('stroke'), d: l.getAttribute('d'),
            }))"""
        )

    def line(self, site):
        for l in self.lines():
            if l["site"] == site:
                return l
        raise AssertionError(f"找不到站点线 {site}")

    def board_labels(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="board-label"]')].map(g => ({
              key: g.dataset.key, opacity: Number(g.dataset.opacity), visible: g.dataset.visible === 'true',
              rank: g.querySelector('.bl-rank').textContent,
              rankX: Number(g.querySelector('.bl-rank').getAttribute('x')), rankY: Number(g.querySelector('.bl-rank').getAttribute('y')),
              site: g.querySelector('.bl-site').textContent,
              siteX: Number(g.querySelector('.bl-site').getAttribute('x')), siteY: Number(g.querySelector('.bl-site').getAttribute('y')),
              siteOpacity: Number(g.querySelector('.bl-site').getAttribute('opacity') || '1'),
              db: g.querySelector('.bl-db').textContent,
              dbX: Number(g.querySelector('.bl-db').getAttribute('x')), dbY: Number(g.querySelector('.bl-db').getAttribute('y')),
              dbOpacity: Number(g.querySelector('.bl-db').getAttribute('opacity') || '1'),
            }))"""
        )

    def board_label(self, key):
        for b in self.board_labels():
            if b["key"] == key:
                return b
        raise AssertionError(f"找不到榜单标签 {key}")

    def band(self):
        return self.page.evaluate(
            """() => { const r = document.querySelector('[data-testid="slot-band"]'); return {
              x: Number(r.getAttribute('x')), y: Number(r.getAttribute('y')), w: Number(r.getAttribute('width')),
              h: Number(r.getAttribute('height')), opacity: Number(r.getAttribute('data-opacity')),
              visible: r.dataset.visible === 'true' }; }"""
        )

    def static_texts(self, view):
        return self.page.evaluate(
            """(v) => { const g = document.querySelector(`[data-testid="static-${v}"]`); return g ? [...g.querySelectorAll('text')].map(t => t.textContent) : []; }""",
            view,
        )

    def static_opacity(self, view):
        return self.page.evaluate(
            """(v) => { const g = document.querySelector(`[data-testid="static-${v}"]`); return g ? Number(g.getAttribute('opacity')) : null; }""",
            view,
        )

    def static_attr(self, view, testid):
        return self.page.evaluate(
            """([v, t]) => { const g = document.querySelector(`[data-testid="static-${v}"]`); if (!g) return null;
              const e = g.querySelector(`[data-testid="${t}"]`); return e ? { d: e.getAttribute('d'), opacity: e.getAttribute('opacity'), text: e.textContent } : null; }""",
            [view, testid],
        )

    def kpis(self):
        return self.page.evaluate(
            """() => Object.fromEntries([...document.querySelectorAll('[data-testid^="kpi-"]')].map(e => [e.dataset.testid, e.textContent]))"""
        )

    def legend(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="legend-item"]')].map(e => ({
              site: e.dataset.site, name: e.querySelector('.legend-name').textContent,
              num: e.querySelector('.legend-num').textContent,
              pressed: e.getAttribute('aria-pressed') === 'true', active: e.classList.contains('is-active'),
              dot: e.querySelector('.legend-dot').style.background }))"""
        )

    def events(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="event-item"]')].map(e => ({
              event: e.dataset.event, name: e.querySelector('.event-name').textContent,
              num: e.querySelector('.event-num').textContent,
              dot: e.querySelector('.legend-dot').style.background }))"""
        )

    def site_detail(self):
        return self.page.evaluate(
            """() => { const d = document.querySelector('[data-testid="site-detail"]'); return {
              site: d.dataset.site, text: d.innerText,
              chip: document.querySelector('[data-testid="site-chip"]').textContent,
              now: (document.querySelector('[data-testid="site-now"]') || {}).textContent || '' }; }"""
        )

    def tooltip(self):
        return self.page.evaluate(
            """() => { const t = document.querySelector('[data-testid="tooltip"]'); return {
              hidden: t.hidden, text: t.innerText, left: t.style.left, top: t.style.top }; }"""
        )

    def tabs(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="view-tab"]')].map(e => ({
              view: e.dataset.view, selected: e.getAttribute('aria-selected') === 'true',
              tabindex: e.getAttribute('tabindex'), role: e.getAttribute('role'), active: e.classList.contains('is-active') }))"""
        )

    def slot_buttons(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="slot-btn"]')].map(e => ({
              slot: Number(e.dataset.slot), checked: e.getAttribute('aria-checked') === 'true',
              tabindex: e.getAttribute('tabindex'), role: e.getAttribute('role'),
              text: e.innerText.replace(/\\s+/g, ' ').trim(),
              w: Math.round(e.getBoundingClientRect().width), h: Math.round(e.getBoundingClientRect().height) }))"""
        )

    def table(self):
        return self.page.evaluate(
            """() => { const t = document.querySelector('[data-testid="data-table"]'); return {
              headers: [...t.querySelectorAll('thead th')].map(th => th.textContent.trim()),
              rows: [...t.querySelectorAll('tbody tr')].map(tr => [...tr.querySelectorAll('td')].map(td => td.textContent.trim())),
              rowCount: t.querySelectorAll('tbody tr').length,
              hidden: document.querySelector('[data-testid="data-table-wrap"]').hidden,
              expanded: document.querySelector('[data-testid="table-toggle"]').getAttribute('aria-expanded'),
              wrapScrollW: document.querySelector('[data-testid="data-table-wrap"]').scrollWidth,
              wrapClientW: document.querySelector('[data-testid="data-table-wrap"]').clientWidth,
            }; }"""
        )

    def play_button(self):
        return self.page.evaluate(
            """() => { const b = document.querySelector('[data-testid="play-toggle"]'); return { text: b.textContent.trim(), pressed: b.getAttribute('aria-pressed') === 'true' }; }"""
        )

    def dom_identity(self):
        """给 96 个标记打上临时 JS 标记，返回其引用以便之后断言 DOM 未被重建。"""
        self.page.evaluate("() => { window.__markRefs = [...document.querySelectorAll('[data-testid=\"mark\"]')]; }")
        return True

    def dom_identity_ok(self):
        return self.page.evaluate(
            """() => { const now = [...document.querySelectorAll('[data-testid="mark"]')];
              return now.length === window.__markRefs.length && now.every((el, i) => el === window.__markRefs[i]); }"""
        )


def _make_context(browser, **kwargs):
    opts = {"viewport": {"width": 1440, "height": 960}, "offline": True, "accept_downloads": True}
    opts.update(kwargs)
    return browser.new_context(**opts)


def _attach(page):
    errors = []
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    return errors


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture
def app(browser):
    ctx = _make_context(browser)
    page = ctx.new_page()
    errors = _attach(page)
    a = App(page, errors).goto()
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def clock_app(browser):
    """虚拟时钟：用于动画中帧、打断、播放与精确时长断言。"""
    ctx = _make_context(browser)
    page = ctx.new_page()
    errors = _attach(page)
    page.clock.install()
    a = App(page, errors, clock=True).goto()
    page.wait_for_timeout(120)
    page.clock.pause_at(page.evaluate("new Date().toISOString()"))
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def mobile_app(browser):
    ctx = _make_context(browser, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
    page = ctx.new_page()
    errors = _attach(page)
    a = App(page, errors).goto()
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def reduced_app(browser):
    ctx = _make_context(browser, reduced_motion="reduce")
    page = ctx.new_page()
    errors = _attach(page)
    page.clock.install()
    a = App(page, errors, clock=True).goto()
    page.wait_for_timeout(120)
    page.clock.pause_at(page.evaluate("new Date().toISOString()"))
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()
