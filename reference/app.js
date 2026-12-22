// 听城 · 栖川夏至二十四小时声景志 — 页面编排：SVG 构建、连续变形、交互、导出。
// 依赖 data.js（window.STORY_DATA）与 engine.js（window.SOUND_ENGINE）；无第三方库、无网络请求。
(function () {
  'use strict';

  var E = window.SOUND_ENGINE;
  var C = E.C;
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  var FONT_BODY = "'Noto Sans SC', 'Microsoft YaHei', 'PingFang SC', 'Hiragino Sans GB', 'Segoe UI', sans-serif";
  var FONT_NUM = "'Cascadia Mono', Consolas, 'SFMono-Regular', Menlo, monospace";
  var FONT_DISPLAY = "'Noto Serif SC', 'Songti SC', STSong, SimSun, 'Source Han Serif SC', serif";

  var model = null;
  var state = null;
  var cur = null;
  var anim = null;
  var playing = false;
  var timer = null;
  var speed = 1;
  var reduced = false;
  var toastTimer = null;
  var svgW = 0, svgH = 0, isCompact = false;
  var dom = {};
  var markEls = {}, capEls = {}, lineEls = {}, boardEls = {};
  var tabEls = {}, slotEls = {}, legendEls = {}, staticEls = {};
  var STATIC_HOST = null, MARK_HOST = null, CAP_HOST = null, LINE_HOST = null, LABEL_HOST = null, BAND_HOST = null;

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function f(n) { return (Math.round(n * 100) / 100).toString(); }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }

  // ======================================================================
  // 静态层（每视图一份，按 axes 生成；导出复用同一函数）
  // ======================================================================

  function xTickMarkup(axes, compact) {
    var out = [];
    var ticks = axes.slotTicks || axes.xTicks || [];
    ticks.forEach(function (t) {
      out.push('<text x="' + f(t.x) + '" y="' + f(axes.plot.y1 + (compact ? 14 : 20)) + '" text-anchor="middle" fill="' + C.muted + '" font-size="' + (compact ? 8 : 10.5) + '" font-family="' + FONT_NUM + '">' + esc(compact ? t.short : t.label) + '</text>');
    });
    return out.join('');
  }

  function daypartMarkup(axes, compact) {
    var out = [];
    var P = axes.plot;
    axes.dayparts.forEach(function (d) {
      out.push('<rect x="' + f(d.x) + '" y="' + f(P.y0 - 6) + '" width="' + f(d.w) + '" height="' + f(P.y1 - P.y0 + 12) + '" fill="' + d.tone + '" data-testid="daypart-band" data-part="' + d.part + '"/>');
      var lab = compact ? d.name : (d.name + ' ' + d.range);
      out.push('<text x="' + f(d.x + d.w / 2) + '" y="' + f(P.y0 - (compact ? 8 : 14)) + '" text-anchor="middle" fill="' + C.muted + '" font-size="' + (compact ? 9 : 11) + '" letter-spacing="1">' + esc(lab) + '</text>');
    });
    return out.join('');
  }

  function staticMarkup(view, axes, opts) {
    opts = opts || {};
    var compact = !!axes.compact;
    var P = axes.plot;
    var out = [];
    if (view !== 'board') out.push(daypartMarkup(axes, compact));
    if (view === 'wave') {
      axes.lanes.forEach(function (ln) {
        out.push('<line x1="' + f(P.x0) + '" y1="' + f(ln.cy) + '" x2="' + f(P.x1) + '" y2="' + f(ln.cy) + '" stroke="' + C.gridSoft + '" stroke-width="1"/>');
        if (compact) {
          out.push('<text x="' + f(P.x0 - 6) + '" y="' + f(ln.cy + 3.5) + '" text-anchor="end" fill="' + C.textSoft + '" font-size="9.5">' + esc(ln.short) + '</text>');
        } else {
          out.push('<text x="' + f(P.x0 - 10) + '" y="' + f(ln.cy - 1) + '" text-anchor="end" fill="' + C.textSoft + '" font-size="12">' + esc(ln.name) + '</text>');
          out.push('<text x="' + f(P.x0 - 10) + '" y="' + f(ln.cy + 12) + '" text-anchor="end" fill="' + C.muted + '" font-size="9.5" font-family="' + FONT_NUM + '">均值 ' + f(ln.mean) + '</text>');
        }
      });
      out.push(xTickMarkup(axes, compact));
    } else if (view === 'curve') {
      axes.yTicks.forEach(function (t) {
        out.push('<line x1="' + f(P.x0) + '" y1="' + f(t.y) + '" x2="' + f(P.x1) + '" y2="' + f(t.y) + '" stroke="' + C.gridSoft + '" stroke-width="1"/>');
        out.push('<text x="' + f(P.x0 - 8) + '" y="' + f(t.y + 3.5) + '" text-anchor="end" fill="' + C.muted + '" font-size="' + (compact ? 8.5 : 10.5) + '" font-family="' + FONT_NUM + '">' + esc(t.label) + '</text>');
      });
      out.push('<text x="' + f(P.x0 - 8) + '" y="' + f(P.y0 - (compact ? 18 : 24)) + '" text-anchor="end" fill="' + C.faint + '" font-size="' + (compact ? 8 : 9.5) + '">dB(A)</text>');
      out.push('<path d="' + axes.threshold.d + '" fill="none" stroke="' + C.amber + '" stroke-width="1.5" stroke-dasharray="6 5" opacity="0.82" data-testid="threshold"/>');
      axes.threshold.labels.forEach(function (l) {
        out.push('<text x="' + f(l.x) + '" y="' + f(l.y) + '" text-anchor="' + l.anchor + '" fill="' + C.amber + '" font-size="' + (compact ? 8 : 10) + '" opacity="0.92">' + esc(l.text) + '</text>');
      });
      out.push(xTickMarkup(axes, compact));
    } else if (view === 'spectrum') {
      var tints = { high: 'rgba(192,132,252,0.07)', mid: 'rgba(94,234,212,0.05)', low: 'rgba(56,189,248,0.06)' };
      axes.bands.forEach(function (b) {
        out.push('<rect x="' + f(P.x0) + '" y="' + f(b.y) + '" width="' + f(P.x1 - P.x0) + '" height="' + f(b.h) + '" fill="' + tints[b.id] + '" data-testid="freq-band" data-band="' + b.id + '"/>');
      });
      axes.freqTicks.forEach(function (t) {
        out.push('<line x1="' + f(P.x0) + '" y1="' + f(t.y) + '" x2="' + f(P.x1) + '" y2="' + f(t.y) + '" stroke="' + C.gridSoft + '" stroke-width="1"/>');
        out.push('<text x="' + f(P.x0 - 8) + '" y="' + f(t.y + 3.5) + '" text-anchor="end" fill="' + C.muted + '" font-size="' + (compact ? 8 : 10) + '" font-family="' + FONT_NUM + '">' + esc(t.label) + '</text>');
      });
      out.push('<text x="' + f(P.x0 - 8) + '" y="' + f(P.y0 - (compact ? 18 : 24)) + '" text-anchor="end" fill="' + C.faint + '" font-size="' + (compact ? 8 : 9.5) + '">Hz</text>');
      axes.bands.forEach(function (b) {
        if (compact) return;
        var txt = b.name + ' ' + b.range;
        var tw = 0;
        for (var ci = 0; ci < txt.length; ci += 1) tw += txt.charCodeAt(ci) > 255 ? 10 : 5.6;
        var ty = b.y + b.h / 2;
        out.push('<rect x="' + f(P.x1 - 12 - tw - 8) + '" y="' + f(ty - 7.5) + '" width="' + f(tw + 8) + '" height="15" rx="3" fill="rgba(8,17,31,0.82)" stroke="rgba(148,163,184,0.16)" stroke-width="0.6"/>');
        out.push('<text x="' + f(P.x1 - 12) + '" y="' + f(ty + 3.5) + '" text-anchor="end" fill="' + C.muted + '" font-size="10" opacity="0.95">' + esc(txt) + '</text>');
      });
      out.push(xTickMarkup(axes, compact));
    } else if (view === 'score') {
      axes.rows.forEach(function (r, i) {
        if (i > 0) out.push('<line x1="' + f(P.x0) + '" y1="' + f(r.y) + '" x2="' + f(P.x1) + '" y2="' + f(r.y) + '" stroke="' + C.gridSoft + '" stroke-width="1"/>');
        if (compact) {
          out.push('<text x="' + f(P.x0 - 6) + '" y="' + f(r.cy + 3.2) + '" text-anchor="end" fill="' + C.textSoft + '" font-size="8.5">' + esc(r.name + ' ' + r.count) + '</text>');
        } else {
          out.push('<circle cx="' + f(P.x0 - 52) + '" cy="' + f(r.cy) + '" r="4" fill="' + r.color + '"/>');
          out.push('<text x="' + f(P.x0 - 44) + '" y="' + f(r.cy + 4) + '" fill="' + C.textSoft + '" font-size="11.5">' + esc(r.name) + '</text>');
          out.push('<text x="' + f(P.x0 - 7) + '" y="' + f(r.cy + 4) + '" text-anchor="end" fill="' + C.muted + '" font-size="10" font-family="' + FONT_NUM + '">' + esc(String(r.count)) + '</text>');
        }
      });
      for (var s = 1; s < 12; s += 1) {
        var vx = P.x0 + s * (P.x1 - P.x0) / 12;
        out.push('<line x1="' + f(vx) + '" y1="' + f(P.y0) + '" x2="' + f(vx) + '" y2="' + f(P.y1) + '" stroke="' + C.gridSoft + '" stroke-width="1"/>');
      }
      out.push(xTickMarkup(axes, compact));
    } else if (view === 'board') {
      for (var c = 1; c < axes.cols; c += 1) {
        var bx = P.x0 + c * (axes.colW + axes.gap) - axes.gap / 2;
        out.push('<line x1="' + f(bx) + '" y1="' + f(P.y0) + '" x2="' + f(bx) + '" y2="' + f(P.y1) + '" stroke="' + C.gridSoft + '" stroke-width="1"/>');
      }
    }
    return out.join('');
  }

  // ======================================================================
  // 构建
  // ======================================================================

  function buildStaticLayers(axes) {
    var html = [];
    E.VIEWS.forEach(function (v) {
      html.push('<g data-testid="static-' + v + '" data-static-view="' + v + '" opacity="0" pointer-events="none">' + staticMarkup(v, axes[v]) + '</g>');
    });
    STATIC_HOST.innerHTML = html.join('');
    staticEls = {};
    E.VIEWS.forEach(function (v) { staticEls[v] = $('[data-testid="static-' + v + '"]', STATIC_HOST); });
  }

  function buildMarks() {
    var frag = document.createDocumentFragment();
    model.rows.forEach(function (row) {
      var el = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      el.setAttribute('data-testid', 'mark');
      el.setAttribute('data-key', row.key);
      el.setAttribute('data-site', row.site);
      el.setAttribute('data-slot', String(row.slot));
      el.setAttribute('data-event', row.event);
      el.setAttribute('fill', row.eventColor);
      el.setAttribute('stroke', 'none');
      el.setAttribute('stroke-width', '0');
      el.setAttribute('opacity', '0');
      el.setAttribute('d', 'M0 0');
      el.addEventListener('pointerenter', onMarkEnter);
      el.addEventListener('pointermove', onMarkMove);
      el.addEventListener('pointerleave', onMarkLeave);
      el.addEventListener('click', onMarkClick);
      markEls[row.key] = el;
      frag.appendChild(el);
    });
    MARK_HOST.appendChild(frag);
  }

  function buildCaps() {
    var frag = document.createDocumentFragment();
    model.rows.forEach(function (row) {
      var el = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      el.setAttribute('data-testid', 'peak-cap');
      el.setAttribute('data-key', row.key);
      el.setAttribute('fill', 'none');
      el.setAttribute('stroke', row.eventColor);
      el.setAttribute('stroke-width', '1.7');
      el.setAttribute('stroke-linecap', 'round');
      el.setAttribute('opacity', '0');
      el.setAttribute('d', 'M0 0');
      capEls[row.key] = el;
      frag.appendChild(el);
    });
    CAP_HOST.appendChild(frag);
  }

  function buildLines() {
    var frag = document.createDocumentFragment();
    model.sites.forEach(function (site) {
      var el = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      el.setAttribute('data-testid', 'site-line');
      el.setAttribute('data-site', site.id);
      el.setAttribute('data-points', '12');
      el.setAttribute('fill', 'none');
      el.setAttribute('stroke', site.color);
      el.setAttribute('stroke-width', '1.8');
      el.setAttribute('stroke-linecap', 'round');
      el.setAttribute('stroke-linejoin', 'round');
      el.setAttribute('opacity', '0');
      el.setAttribute('d', '');
      lineEls[site.id] = el;
      frag.appendChild(el);
    });
    LINE_HOST.appendChild(frag);
  }

  function buildBoardLabels() {
    var frag = document.createDocumentFragment();
    model.rows.forEach(function (row) {
      var g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
      g.setAttribute('data-testid', 'board-label');
      g.setAttribute('data-key', row.key);
      g.setAttribute('opacity', '0');
      var rank = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      rank.setAttribute('class', 'bl-rank');
      rank.setAttribute('text-anchor', 'end');
      rank.setAttribute('font-size', '10.5');
      rank.setAttribute('font-family', FONT_NUM);
      rank.setAttribute('fill', C.muted);
      rank.textContent = '#' + row.rank;
      var site = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      site.setAttribute('class', 'bl-site');
      site.setAttribute('text-anchor', 'start');
      site.setAttribute('font-size', '9.5');
      site.setAttribute('font-weight', '700');
      site.setAttribute('fill', '#0b1628');
      site.textContent = row.siteShort;
      var db = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      db.setAttribute('class', 'bl-db');
      db.setAttribute('text-anchor', 'start');
      db.setAttribute('font-size', '10.5');
      db.setAttribute('font-family', FONT_NUM);
      db.setAttribute('fill', C.textSoft);
      db.textContent = E.fmt1(row.laeq);
      g.appendChild(rank);
      g.appendChild(site);
      g.appendChild(db);
      boardEls[row.key] = { g: g, rank: rank, site: site, db: db };
      frag.appendChild(g);
    });
    LABEL_HOST.appendChild(frag);
  }

  function buildLegends() {
    var host = dom.siteLegend;
    var html = [];
    model.sites.forEach(function (s) {
      var mean = model.bySite[s.id].mean;
      html.push('<button type="button" class="legend-item" data-testid="legend-item" data-site="' + s.id + '" aria-pressed="false">' +
        '<span class="legend-dot" data-color="' + s.color + '"></span>' +
        '<span class="legend-name">' + esc(s.name) + '</span>' +
        '<span class="legend-num">' + esc(E.fmt1(mean)) + '</span></button>');
    });
    host.innerHTML = html.join('');
    $$('.legend-dot', host).forEach(function (el) { el.style.background = el.dataset.color; });
    $$('[data-testid="legend-item"]', host).forEach(function (el) {
      legendEls[el.dataset.site] = el;
      el.addEventListener('click', function () { toggleSite(el.dataset.site); });
    });
    var ehost = dom.eventLegend;
    var ehtml = [];
    model.eventCounts.forEach(function (e) {
      ehtml.push('<span class="event-item" data-testid="event-item" data-event="' + e.id + '">' +
        '<span class="legend-dot" data-color="' + e.color + '"></span>' +
        '<span class="event-name">' + esc(e.name) + '</span>' +
        '<span class="event-num">' + e.count + '</span></span>');
    });
    ehost.innerHTML = ehtml.join('');
    $$('.legend-dot', ehost).forEach(function (el) { el.style.background = el.dataset.color; });
  }

  function buildSlotButtons() {
    var host = dom.slotGroup;
    var html = [];
    model.slots.forEach(function (s) {
      html.push('<button type="button" role="radio" data-testid="slot-btn" data-slot="' + s.slot + '" aria-checked="false" tabindex="-1">' +
        '<b>' + esc(s.label) + '</b><span>' + esc({ night: '夜', dawn: '晨', day: '昼', dusk: '暮' }[s.part]) + '</span></button>');
    });
    host.innerHTML = html.join('');
    $$('[data-testid="slot-btn"]', host).forEach(function (el) {
      slotEls[Number(el.dataset.slot)] = el;
      el.addEventListener('click', function () { setSlot(Number(el.dataset.slot)); });
    });
  }

  function fillKpis() {
    model.kpis.forEach(function (k) {
      var v = $('[data-testid="' + k.testid + '"]');
      var s = $('[data-testid="' + k.subTestid + '"]');
      if (v) v.textContent = k.value;
      if (s) s.textContent = k.sub;
    });
    var eu = $('[data-testid="kpi-event-unit"]');
    if (eu) {
      var ek = model.kpis.filter(function (x) { return x.id === 'event'; })[0];
      if (ek) eu.textContent = ek.unit;
    }
  }

  function buildTable() {
    var html = [];
    model.slots.forEach(function (sl) {
      model.sites.forEach(function (site) {
        var r = model.rowByKey[E.rowKey(site.id, sl.slot)];
        var bandName = model.bands.filter(function (b) { return b.id === r.band; })[0].name;
        html.push('<tr data-key="' + r.key + '" data-site="' + r.site + '" data-slot="' + r.slot + '"' + (r.exceed ? ' class="row-exceed"' : '') + '>' +
          '<td>' + esc(sl.label) + '</td><td>' + esc(site.name) + '</td>' +
          '<td class="num">' + esc(E.fmt1(r.laeq)) + '</td><td class="num">' + esc(E.fmt1(r.lmax)) + '</td><td class="num">' + esc(E.fmt1(r.delta)) + '</td>' +
          '<td class="num">' + r.freq + '</td><td>' + esc(bandName) + '</td><td>' + esc(r.eventName) + '</td>' +
          '<td class="num">' + r.count + '</td><td class="num">' + esc(E.fmt1(r.limit)) + '</td><td>' + (r.exceed ? '是' : '否') + '</td>' +
          '<td class="num">#' + r.rank + '</td></tr>');
      });
    });
    dom.tableBody.innerHTML = html.join('');
  }

  // ======================================================================
  // 应用当前帧
  // ======================================================================

  function selectedOf(row) {
    if (state.site) return row.site === state.site;
    return row.slot === state.slot;
  }

  function applyCur() {
    if (!cur) return;
    E.VIEWS.forEach(function (v) {
      if (staticEls[v]) staticEls[v].setAttribute('opacity', f(cur.viewOpacity[v]));
    });
    // 选中时段色带
    if (dom.band) {
      dom.band.setAttribute('x', f(cur.band.x));
      dom.band.setAttribute('y', f(cur.band.y));
      dom.band.setAttribute('width', f(cur.band.w));
      dom.band.setAttribute('height', f(cur.band.h));
      dom.band.setAttribute('opacity', f(cur.band.opacity));
      dom.band.setAttribute('data-opacity', f(cur.band.opacity));
      dom.band.setAttribute('data-visible', cur.band.opacity > 0.001 ? 'true' : 'false');
    }
    // 站点折线（由当前标记中心重算）
    model.sites.forEach(function (site) {
      var el = lineEls[site.id];
      var ln = cur.lines[site.id];
      var pts = model.rows.filter(function (r) { return r.site === site.id; }).sort(function (a, b) { return a.slot - b.slot; });
      var d = pts.map(function (r, i) {
        var m = cur.marks[r.key];
        return (i === 0 ? 'M' : 'L') + f(m.x + m.w / 2) + ' ' + f(m.y + m.h / 2);
      }).join(' ');
      el.setAttribute('d', d);
      el.setAttribute('opacity', f(ln.opacity));
      el.setAttribute('stroke-width', f(ln.width));
      el.setAttribute('data-opacity', f(ln.opacity));
      el.setAttribute('data-width', f(ln.width));
      el.setAttribute('data-visible', ln.opacity > 0.001 ? 'true' : 'false');
    });
    // 标记
    model.rows.forEach(function (row) {
      var m = cur.marks[row.key];
      var el = markEls[row.key];
      var sel = selectedOf(row);
      el.setAttribute('d', E.markPath(m.x, m.y, m.w, m.h, m.r));
      el.setAttribute('opacity', f(m.opacity));
      el.setAttribute('data-x', f(m.x));
      el.setAttribute('data-y', f(m.y));
      el.setAttribute('data-w', f(m.w));
      el.setAttribute('data-h', f(m.h));
      el.setAttribute('data-r', f(m.r));
      el.setAttribute('data-cx', f(m.x + m.w / 2));
      el.setAttribute('data-cy', f(m.y + m.h / 2));
      el.setAttribute('data-opacity', f(m.opacity));
      el.setAttribute('data-visible', m.opacity > 0.001 ? 'true' : 'false');
      el.setAttribute('data-selected', sel ? 'true' : 'false');
      el.setAttribute('stroke', sel ? '#ffffff' : 'none');
      el.setAttribute('stroke-width', sel ? '1.6' : '0');
    });
    // 峰值帽
    model.rows.forEach(function (row) {
      var c = cur.caps[row.key];
      var el = capEls[row.key];
      var d = c.halfW > 0.01
        ? 'M' + f(c.cx - c.halfW) + ' ' + f(c.topY) + 'H' + f(c.cx + c.halfW) + 'M' + f(c.cx - c.halfW) + ' ' + f(c.botY) + 'H' + f(c.cx + c.halfW)
        : 'M0 0';
      el.setAttribute('d', d);
      el.setAttribute('opacity', f(c.opacity));
      el.setAttribute('data-opacity', f(c.opacity));
      el.setAttribute('data-visible', c.opacity > 0.01 ? 'true' : 'false');
    });
    // 榜单标签
    model.rows.forEach(function (row) {
      var b = cur.boardLabels[row.key];
      var be = boardEls[row.key];
      be.g.setAttribute('opacity', f(b.opacity));
      be.g.setAttribute('data-opacity', f(b.opacity));
      be.g.setAttribute('data-visible', b.opacity > 0.001 ? 'true' : 'false');
      be.rank.setAttribute('x', f(b.x));
      be.rank.setAttribute('y', f(b.y));
      be.site.setAttribute('x', f(b.sx));
      be.site.setAttribute('y', f(b.y));
      be.db.setAttribute('x', f(b.dx));
      be.db.setAttribute('y', f(b.y));
      var m = cur.marks[row.key];
      var showSite = !isCompact && m.w >= 26;
      be.site.setAttribute('opacity', showSite ? '1' : '0');
      be.db.setAttribute('opacity', isCompact ? '0' : '1');
    });
  }

  // ======================================================================
  // 动画
  // ======================================================================

  function startAnim(from, to, duration, target) {
    if (anim && anim.raf) cancelAnimationFrame(anim.raf);
    anim = null;
    if (duration <= 0) {
      cur = to;
      animating(false);
      applyCur();
      updateLive();
      return;
    }
    animating(true);
    var t0 = (window.performance && performance.now) ? performance.now() : Date.now();
    function frame(now) {
      var t = Math.min(1, Math.max(0, (now - t0) / duration));
      var e = 1 - Math.pow(1 - t, 3);
      cur = E.lerpAnim(from, to, e);
      applyCur();
      if (t < 1) {
        anim.raf = requestAnimationFrame(frame);
      } else {
        cur = to;
        anim = null;
        animating(false);
        applyCur();
        updateLive();
      }
    }
    anim = { raf: requestAnimationFrame(frame) };
  }

  function animating(v) {
    document.body.dataset.animating = v ? 'true' : 'false';
  }

  // ======================================================================
  // 状态与读数
  // ======================================================================

  function setState(patch, opts) {
    opts = opts || {};
    var prev = state;
    var next = { view: patch.view != null ? patch.view : state.view, slot: patch.slot != null ? patch.slot : state.slot, site: patch.site != null ? patch.site : state.site };
    if (next.view === prev.view && next.slot === prev.slot && next.site === prev.site) return;
    state = next;
    applyStateChrome();
    updateReadouts();
    updateHash();
    if (playing && !opts.fromPlay && (next.slot !== prev.slot || next.view !== prev.view)) rescheduleTick();
    var target = computeLayout();
    var targetAnim = E.cloneAnim(target);
    var fromAnim = E.cloneAnim(cur);
    var duration = reduced ? 0 : (opts.duration != null ? opts.duration : E.DURATION);
    startAnim(fromAnim, targetAnim, duration, target);
  }

  function applyStateChrome() {
    var b = document.body;
    b.dataset.view = state.view;
    b.dataset.slot = String(state.slot);
    b.dataset.site = state.site || '';
    b.dataset.playing = playing ? 'true' : 'false';
    b.dataset.reduced = reduced ? 'true' : 'false';
    E.VIEWS.forEach(function (v) {
      var el = tabEls[v];
      if (!el) return;
      var sel = v === state.view;
      el.setAttribute('aria-selected', sel ? 'true' : 'false');
      el.setAttribute('tabindex', sel ? '0' : '-1');
      el.classList.toggle('is-active', sel);
    });
    model.slots.forEach(function (s) {
      var el = slotEls[s.slot];
      if (!el) return;
      var sel = s.slot === state.slot;
      el.setAttribute('aria-checked', sel ? 'true' : 'false');
      el.setAttribute('tabindex', sel ? '0' : '-1');
      el.classList.toggle('is-active', sel);
    });
    model.sites.forEach(function (s) {
      var el = legendEls[s.id];
      if (!el) return;
      var sel = s.id === state.site;
      el.setAttribute('aria-pressed', sel ? 'true' : 'false');
      el.setAttribute('data-selected', sel ? 'true' : 'false');
      el.classList.toggle('is-active', sel);
    });
    var pb = dom.playBtn;
    if (pb) {
      pb.setAttribute('aria-pressed', playing ? 'true' : 'false');
      pb.textContent = playing ? '⏸ 暂停' : '▶ 播放';
      pb.classList.toggle('is-playing', playing);
    }
  }

  function updateReadouts() {
    var v = state.view;
    var sl = model.slotByNum[state.slot];
    dom.eyebrow.textContent = '视图 ' + (E.VIEWS.indexOf(v) + 1) + ' / 5 · 同一批 96 段声景';
    dom.title.textContent = E.VIEW_LABELS[v] + ' · ' + sl.label;
    dom.subtitle.textContent = E.VIEW_SUBTITLES[v];
    dom.hint.textContent = E.VIEW_HINTS[v];
    dom.chartDesc.textContent = '听城 · 栖川夏至 24 小时声景：8 个采样点 × 12 个时段共 96 段，五种视图连续变形。当前视图「' + E.VIEW_LABELS[v] + '」，选中时段 ' + sl.label + '（' + sl.start + '–' + sl.end + '）。' + E.VIEW_SUBTITLES[v] + '。';
    dom.insight.textContent = E.insight(model, state);
    updateSiteDetail();
    updateLive();
  }

  function updateSiteDetail() {
    var siteId = state.site || model.aggregates.loudSite;
    var sm = E.siteSummary(model, siteId);
    var row = model.rowByKey[E.rowKey(siteId, state.slot)];
    var chip = state.site ? '已选站点' : '最闹站点';
    var bandName = model.bands.filter(function (b) { return b.id === row.band; })[0].name;
    dom.siteDetail.dataset.site = siteId;
    dom.siteChip.textContent = chip;
    dom.siteDetail.innerHTML =
      '<p class="site-name">' + esc(sm.site.name) + '<span class="site-kind">' + esc(sm.site.kind) + '</span></p>' +
      '<p class="site-blurb">' + esc(sm.site.blurb) + '</p>' +
      '<dl class="site-stats">' +
        '<div><dt>全天均值</dt><dd>' + esc(E.fmt1(sm.mean)) + ' dB(A)</dd></div>' +
        '<div><dt>夜间 / 昼间</dt><dd>' + esc(E.fmt1(sm.nightMean)) + ' / ' + esc(E.fmt1(sm.dayMean)) + '</dd></div>' +
        '<div><dt>最高 / 最低</dt><dd>' + esc(E.fmt1(sm.max)) + ' / ' + esc(E.fmt1(sm.min)) + '</dd></div>' +
        '<div><dt>超标片段</dt><dd>' + sm.exceed + ' 段（夜 ' + sm.nightExceed + ' / 昼 ' + sm.dayExceed + '）</dd></div>' +
        '<div><dt>主导事件</dt><dd>' + esc(sm.topEvent ? sm.topEvent.name + ' ' + sm.topEvent.count + ' 段' : '—') + '</dd></div>' +
      '</dl>' +
      '<p class="site-now" data-testid="site-now">' + esc(row.slotLabel) + '：<b>' + esc(E.fmt1(row.laeq)) + ' dB(A)</b> · ' + esc(row.eventName) + ' · ' + esc(bandName) + ' · 本时段第 ' + row.slotRank + ' 响 · 全天第 ' + row.rank + ' 名</p>';
  }

  function updateLive() {
    if (playing) {
      dom.live.textContent = '播放中：' + E.VIEW_LABELS[state.view] + ' · ' + model.slotByNum[state.slot].label;
      return;
    }
    var sl = model.slotByNum[state.slot];
    dom.live.textContent = '当前：' + E.VIEW_LABELS[state.view] + ' · ' + sl.label + '（' + sl.start + '–' + sl.end + '）';
  }

  function setLive(msg) { dom.live.textContent = msg; }

  function updateHash() {
    var h = E.buildHash(state);
    if (location.hash !== h) {
      try { history.replaceState(null, '', h); } catch (e) { location.hash = h; }
    }
  }

  // ======================================================================
  // 交互
  // ======================================================================

  function setView(v) {
    if (E.VIEWS.indexOf(v) < 0) return;
    setState({ view: v });
  }
  function setSlot(n) {
    if (!(n >= 1 && n <= 12)) return;
    setState({ slot: n });
  }
  function toggleSite(id) {
    if (!model.siteById[id]) return;
    setState({ site: state.site === id ? '' : id });
  }

  function onMarkEnter(ev) {
    showTooltip(ev.currentTarget.dataset.key, ev);
  }
  function onMarkMove(ev) {
    positionTooltip(ev);
  }
  function onMarkLeave() {
    hideTooltip();
  }
  function onMarkClick(ev) {
    var key = ev.currentTarget.dataset.key;
    var row = model.rowByKey[key];
    if (!row) return;
    hideTooltip();
    if (state.site === row.site && state.slot === row.slot) setState({ site: '' });
    else setState({ site: row.site, slot: row.slot });
  }

  function tooltipHtml(row) {
    var bandName = model.bands.filter(function (b) { return b.id === row.band; })[0].name;
    return '<p class="tt-head"><b>' + esc(row.siteName) + '</b><span>' + esc(row.slotLabel) + '</span></p>' +
      '<dl class="tt-grid">' +
      '<div><dt>LAeq</dt><dd><b>' + esc(E.fmt1(row.laeq)) + '</b> dB(A)</dd></div>' +
      '<div><dt>Lmax</dt><dd>' + esc(E.fmt1(row.lmax)) + ' dB(A)</dd></div>' +
      '<div><dt>峰均差</dt><dd>' + esc(E.fmt1(row.delta)) + ' dB</dd></div>' +
      '<div><dt>主导事件</dt><dd>' + esc(row.eventName) + ' × ' + row.count + '</dd></div>' +
      '<div><dt>主导频率</dt><dd>' + row.freq + ' Hz · ' + esc(bandName) + '</dd></div>' +
      '<div><dt>限值</dt><dd>' + esc(E.fmt1(row.limit)) + ' dB(A) · ' + (row.exceed ? '超标' : '未超标') + '</dd></div>' +
      '<div><dt>全天名次</dt><dd>#' + row.rank + '（本时段第 ' + row.slotRank + ' 响）</dd></div>' +
      '</dl>';
  }

  function showTooltip(key, ev) {
    var row = model.rowByKey[key];
    if (!row) return;
    dom.tooltip.innerHTML = tooltipHtml(row);
    dom.tooltip.hidden = false;
    positionTooltip(ev);
  }

  function positionTooltip(ev) {
    if (dom.tooltip.hidden) return;
    var wrap = dom.wrap.getBoundingClientRect();
    var tw = dom.tooltip.offsetWidth || 230;
    var th = dom.tooltip.offsetHeight || 170;
    var x = ev.clientX - wrap.left + 14;
    var y = ev.clientY - wrap.top - th - 10;
    if (x + tw > wrap.width - 6) x = ev.clientX - wrap.left - tw - 14;
    if (x < 6) x = 6;
    if (y < 6) y = ev.clientY - wrap.top + 16;
    if (y + th > wrap.height - 6) y = wrap.height - th - 6;
    dom.tooltip.style.left = Math.round(x) + 'px';
    dom.tooltip.style.top = Math.round(y) + 'px';
  }

  function hideTooltip() {
    dom.tooltip.hidden = true;
  }

  function showToast(msg) {
    dom.toast.textContent = msg;
    dom.toast.hidden = false;
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { dom.toast.hidden = true; toastTimer = null; }, 2200);
  }

  // ------------------------------ 播放 ------------------------------

  function clearTick() {
    if (timer) { clearTimeout(timer); timer = null; }
  }

  function scheduleTick() {
    clearTick();
    var interval = reduced ? 1200 : Math.round(E.PLAY_MS / speed);
    timer = setTimeout(function () {
      if (!playing) return;
      var next = state.slot === 12 ? 1 : state.slot + 1;
      setState({ slot: next }, { fromPlay: true, duration: reduced ? 0 : E.DURATION });
      scheduleTick();
    }, interval);
  }

  function rescheduleTick() {
    if (playing) scheduleTick();
  }

  function togglePlay() {
    playing = !playing;
    if (playing) {
      applyStateChrome();
      scheduleTick();
      updateLive();
    } else {
      clearTick();
      applyStateChrome();
      updateLive();
    }
  }

  // ------------------------------ 深链 ------------------------------

  function onHashChange() {
    var parsed = E.parseHash(location.hash, model);
    var next = { view: parsed.view, slot: parsed.slot, site: parsed.site };
    if (next.view === state.view && next.slot === state.slot && next.site === state.site) {
      updateHash();
      return;
    }
    setState(next);
  }

  // ------------------------------ 复制 / 导出 ------------------------------

  function copyLink() {
    var url = location.href;
    function ok() {
      dom.linkStatus.textContent = '链接已复制：' + url;
      showToast('已复制当前视图链接');
    }
    function fail() {
      dom.linkStatus.textContent = '复制失败：请手动复制地址栏链接 ' + url;
      showToast('复制失败，请手动复制地址栏链接');
    }
    function fallback() {
      var okc = false;
      try {
        var ta = document.createElement('textarea');
        ta.value = url;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.left = '-9999px';
        document.body.appendChild(ta);
        ta.select();
        okc = document.execCommand('copy');
        document.body.removeChild(ta);
      } catch (e) { okc = false; }
      if (okc) ok(); else fail();
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(ok, fallback);
    } else {
      fallback();
    }
  }

  function download(filename, text, mime) {
    var blob = new Blob([text], { type: mime });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
  }

  function csvCell(v) { return '"' + String(v).replace(/"/g, '""') + '"'; }

  function buildCsv() {
    var cols = ['时段', '时段标签', '站点', '站点名', 'LAeq(dB(A))', 'Lmax(dB(A))', '峰均差(dB)', '主导频率(Hz)', '频段', '主导事件', '事件次数', '限值(dB(A))', '超标', '名次'];
    var lines = [cols.map(csvCell).join(',')];
    model.slots.forEach(function (sl) {
      model.sites.forEach(function (site) {
        var r = model.rowByKey[E.rowKey(site.id, sl.slot)];
        var bandName = model.bands.filter(function (b) { return b.id === r.band; })[0].name;
        lines.push([
          String(r.slot), sl.label, site.id, site.name, E.fmt1(r.laeq), E.fmt1(r.lmax), E.fmt1(r.delta),
          String(r.freq), bandName, r.eventName, String(r.count), E.fmt1(r.limit), r.exceed ? '是' : '否', String(r.rank)
        ].map(csvCell).join(','));
      });
    });
    return '\uFEFF' + lines.join('\r\n') + '\r\n';
  }

  function exportCsv() {
    var name = 'qichuan-soundscape-2026-soundscape.csv';
    download(name, buildCsv(), 'text/csv;charset=utf-8');
    setLive('已导出数据表：' + name);
    showToast('已导出 ' + name);
  }

  function buildExportSvg() {
    var EW = E.EXPORT_W, EH = E.EXPORT_H;
    var lay = E.layout(model, state, EW, EH, { compact: false, padTop: 140, padBottom: 104 });
    var sl = model.slotByNum[state.slot];
    var out = [];
    out.push('<?xml version="1.0" encoding="UTF-8"?>');
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + EW + '" height="' + EH + '" viewBox="0 0 ' + EW + ' ' + EH + '" role="img" aria-labelledby="exp-title exp-desc">');
    out.push('<title id="exp-title">' + esc(E.STORY_TITLE + ' · ' + E.VIEW_LABELS[state.view] + ' · ' + sl.label) + '</title>');
    out.push('<desc id="exp-desc">' + esc('栖川声景实验室虚构 2026 夏至 24 小时声景：8 个采样点 × 12 个时段共 96 段。' + E.VIEW_SUBTITLES[state.view] + '。' + E.insight(model, state)) + '</desc>');
    out.push('<rect width="' + EW + '" height="' + EH + '" fill="' + C.bg + '"/>');
    out.push('<g font-family="' + FONT_BODY + '" fill="' + C.text + '">');
    out.push('<text x="40" y="40" fill="' + C.mint + '" font-size="12" letter-spacing="2">' + esc(E.STORY_BRAND) + '</text>');
    out.push('<text x="40" y="82" fill="' + C.text + '" font-size="32" font-family="' + FONT_DISPLAY + '" font-weight="700">' + esc(E.STORY_TITLE) + '</text>');
    out.push('<text x="40" y="106" fill="' + C.muted + '" font-size="12.5">' + esc(E.VIEW_LABELS[state.view] + ' · ' + sl.label + '（' + sl.start + '–' + sl.end + '）｜' + E.VIEW_SUBTITLES[state.view]) + '</text>');
    out.push('<text x="1160" y="40" fill="' + C.muted + '" font-size="11.5" text-anchor="end">2026-06-21 夏至 · 单位 dB(A) · 8 站点 × 12 时段</text>');
    out.push('<line x1="40" y1="122" x2="1160" y2="122" stroke="rgba(94,234,212,0.28)"/>');
    // 静态层
    out.push(staticMarkup(state.view, lay.axes[state.view], { exportMode: true }));
    // 选中时段色带
    if (lay.band.opacity > 0.001) {
      out.push('<rect x="' + f(lay.band.x) + '" y="' + f(lay.band.y) + '" width="' + f(lay.band.w) + '" height="' + f(lay.band.h) + '" rx="10" fill="' + C.band + '" stroke="' + C.bandStroke + '" stroke-width="1" opacity="' + f(lay.band.opacity) + '" data-testid="slot-band" data-x="' + f(lay.band.x) + '" data-y="' + f(lay.band.y) + '" data-w="' + f(lay.band.w) + '" data-h="' + f(lay.band.h) + '" data-opacity="' + f(lay.band.opacity) + '"/>');
    }
    // 折线（仅曲线视图可见）
    model.sites.forEach(function (site) {
      if (lay.lines[site.id].opacity <= 0.001) return;
      var pts = model.rows.filter(function (r) { return r.site === site.id; }).sort(function (a, b) { return a.slot - b.slot; }).map(function (r) {
        var m = lay.marks[r.key];
        return { x: m.x + m.w / 2, y: m.y + m.h / 2 };
      });
      out.push('<path d="' + 'M' + pts.map(function (p) { return f(p.x) + ' ' + f(p.y); }).join(' L ') + '" fill="none" stroke="' + site.color + '" stroke-width="' + f(lay.lines[site.id].width) + '" stroke-linecap="round" stroke-linejoin="round" opacity="' + f(lay.lines[site.id].opacity) + '" data-testid="site-line" data-site="' + site.id + '" data-points="12" data-opacity="' + f(lay.lines[site.id].opacity) + '"/>');
    });
    // 峰值帽（仅声纹墙可见）
    model.rows.forEach(function (row) {
      var c = lay.caps[row.key];
      if (c.opacity <= 0.01 || c.halfW <= 0.01) return;
      out.push('<path d="M' + f(c.cx - c.halfW) + ' ' + f(c.topY) + 'H' + f(c.cx + c.halfW) + 'M' + f(c.cx - c.halfW) + ' ' + f(c.botY) + 'H' + f(c.cx + c.halfW) + '" fill="none" stroke="' + row.eventColor + '" stroke-width="1.7" stroke-linecap="round" opacity="' + f(c.opacity) + '" data-testid="peak-cap" data-key="' + row.key + '" data-opacity="' + f(c.opacity) + '"/>');
    });
    // 标记
    model.rows.forEach(function (row) {
      var m = lay.marks[row.key];
      if (m.opacity <= 0.001) return;
      var sel = selectedOf(row);
      out.push('<path d="' + E.markPath(m.x, m.y, m.w, m.h, m.r) + '" fill="' + row.eventColor + '" opacity="' + f(m.opacity) + '"' +
        (sel ? ' stroke="#ffffff" stroke-width="1.6"' : '') +
        ' data-testid="mark" data-key="' + row.key + '" data-site="' + row.site + '" data-slot="' + row.slot + '" data-event="' + row.event + '" data-x="' + f(m.x) + '" data-y="' + f(m.y) + '" data-w="' + f(m.w) + '" data-h="' + f(m.h) + '" data-r="' + f(m.r) + '" data-opacity="' + f(m.opacity) + '" data-selected="' + (sel ? 'true' : 'false') + '"/>');
    });
    // 榜单标签（仅声景榜可见）
    if (state.view === 'board') {
      model.rows.forEach(function (row) {
        var b = lay.boardLabels[row.key];
        if (b.opacity <= 0.001) return;
        var m = lay.marks[row.key];
        out.push('<g data-testid="board-label" data-key="' + row.key + '" opacity="' + f(b.opacity) + '">' +
          '<text x="' + f(b.x) + '" y="' + f(b.y) + '" text-anchor="end" font-size="10.5" font-family="' + FONT_NUM + '" fill="' + C.muted + '">#' + row.rank + '</text>' +
          (m.w >= 38 ? '<text x="' + f(b.sx) + '" y="' + f(b.y) + '" font-size="9.5" font-weight="700" fill="#0b1628">' + esc(row.siteShort) + '</text>' : '') +
          '<text x="' + f(b.dx) + '" y="' + f(b.y) + '" font-size="10.5" font-family="' + FONT_NUM + '" fill="' + C.textSoft + '">' + esc(E.fmt1(row.laeq)) + '</text></g>');
      });
    }
    // 图例：站点（线条色）与事件（颜色 + 段数）
    out.push('<g font-size="11">');
    model.sites.forEach(function (s, i) {
      var x = 40 + i * 140;
      out.push('<line x1="' + x + '" y1="786" x2="' + (x + 14) + '" y2="786" stroke="' + s.color + '" stroke-width="2.4" stroke-linecap="round"/><text x="' + (x + 20) + '" y="790" fill="' + C.textSoft + '">' + esc(s.name) + '</text>');
    });
    model.eventCounts.forEach(function (e, i) {
      var x = 40 + i * 140;
      out.push('<circle cx="' + (x + 5) + '" cy="812" r="5" fill="' + e.color + '"/><text x="' + (x + 15) + '" y="816" fill="' + C.text + '">' + esc(e.name + ' ' + e.count + ' 段') + '</text>');
    });
    out.push('</g>');
    out.push('<text x="40" y="834" fill="' + C.muted + '" font-size="9.5">数据：栖川声景实验室虚构 2026 夏至样本 · 8 站点 × 12 时段 = 96 段 · 单位 dB(A) · 全部内容为虚构合成，仅用于出题与评测</text>');
    out.push('<text x="1160" y="834" fill="' + C.muted + '" font-size="9.5" text-anchor="end">MIT · 听城 QICHUAN SOUNDSCAPE</text>');
    out.push('</g>');
    out.push('</svg>');
    return out.join('\n');
  }

  function exportSvg() {
    var name = 'qichuan-soundscape-2026-' + state.view + '-h' + pad2(state.slot) + '.svg';
    download(name, buildExportSvg(), 'image/svg+xml;charset=utf-8');
    setLive('已导出当前视图：' + name);
    showToast('已导出 ' + name);
  }

  // ======================================================================
  // 布局测量
  // ======================================================================

  function computeLayout() {
    return E.layout(model, state, svgW, svgH, { compact: isCompact });
  }

  function measureAndRebuild(instant) {
    var wrapW = Math.round(dom.wrap.clientWidth);
    var compact = wrapW < 700;
    var W = Math.max(280, wrapW);
    var H = compact ? 380 : 560;
    svgW = W; svgH = H; isCompact = compact;
    dom.svg.setAttribute('width', String(W));
    dom.svg.setAttribute('height', String(H));
    dom.svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    var target = computeLayout();
    buildStaticLayers(target.axes);
    var targetAnim = E.cloneAnim(target);
    if (instant || !cur) {
      cur = targetAnim;
      animating(false);
      applyCur();
    } else {
      var fromAnim = E.cloneAnim(cur);
      startAnim(fromAnim, targetAnim, reduced ? 0 : 260, target);
    }
  }

  // ======================================================================
  // 初始化与事件绑定
  // ======================================================================

  function cacheDom() {
    dom = {
      wrap: $('[data-testid="chart-wrap"]'),
      svg: $('#chart'),
      tooltip: $('[data-testid="tooltip"]'),
      eyebrow: $('[data-testid="view-eyebrow"]'),
      title: $('[data-testid="chart-title"]'),
      subtitle: $('[data-testid="view-subtitle"]'),
      hint: $('[data-testid="view-hint"]'),
      insight: $('[data-testid="insight"]'),
      live: $('[data-testid="live-status"]'),
      chartDesc: $('#chart-desc'),
      band: $('[data-testid="slot-band"]'),
      siteLegend: $('[data-testid="site-legend"]'),
      eventLegend: $('[data-testid="event-legend"]'),
      slotGroup: $('[data-testid="slot-group"]'),
      playBtn: $('[data-testid="play-toggle"]'),
      speedSel: $('[data-testid="speed-select"]'),
      siteDetail: $('[data-testid="site-detail"]'),
      siteChip: $('[data-testid="site-chip"]'),
      tableBody: $('[data-testid="table-body"]'),
      tableToggle: $('[data-testid="table-toggle"]'),
      tableWrap: $('[data-testid="data-table-wrap"]'),
      linkStatus: $('[data-testid="link-status"]'),
      toast: $('[data-testid="toast"]'),
      tabs: $('[data-testid="view-tabs"]')
    };
    STATIC_HOST = $('#static-layers');
    MARK_HOST = $('#mark-layer');
    CAP_HOST = $('#cap-layer');
    LINE_HOST = $('#line-layer');
    LABEL_HOST = $('#label-layer');
    BAND_HOST = $('#band-layer');
  }

  function bindEvents() {
    E.VIEWS.forEach(function (v) {
      var el = $('[data-testid="view-tab"][data-view="' + v + '"]');
      tabEls[v] = el;
      el.addEventListener('click', function () { setView(v); });
    });
    dom.tabs.addEventListener('keydown', function (ev) {
      var t = ev.target.closest ? ev.target.closest('[role="tab"]') : null;
      if (!t) return;
      var idx = E.VIEWS.indexOf(t.dataset.view);
      var next = null;
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') next = (idx + 1) % E.VIEWS.length;
      else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') next = (idx - 1 + E.VIEWS.length) % E.VIEWS.length;
      else if (ev.key === 'Home') next = 0;
      else if (ev.key === 'End') next = E.VIEWS.length - 1;
      if (next == null) return;
      ev.preventDefault();
      var v = E.VIEWS[next];
      setView(v);
      if (tabEls[v]) tabEls[v].focus();
    });

    dom.slotGroup.addEventListener('keydown', function (ev) {
      var t = ev.target.closest ? ev.target.closest('[role="radio"]') : null;
      if (!t) return;
      var curSlot = Number(t.dataset.slot);
      var next = null;
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') next = curSlot === 12 ? 1 : curSlot + 1;
      else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') next = curSlot === 1 ? 12 : curSlot - 1;
      else if (ev.key === 'Home') next = 1;
      else if (ev.key === 'End') next = 12;
      if (next == null) return;
      ev.preventDefault();
      setSlot(next);
      if (slotEls[next]) slotEls[next].focus();
    });

    dom.wrap.addEventListener('keydown', function (ev) {
      var k = ev.key;
      if (k === 'ArrowLeft' || k === 'ArrowRight') {
        ev.preventDefault();
        var next = k === 'ArrowRight' ? (state.slot === 12 ? 1 : state.slot + 1) : (state.slot === 1 ? 12 : state.slot - 1);
        setSlot(next);
      } else if (k === ' ' || k === 'Spacebar' || k === 'p' || k === 'P') {
        ev.preventDefault();
        togglePlay();
      } else if (k === 'Escape') {
        if (state.site) { ev.preventDefault(); setState({ site: '' }); }
      } else if (k >= '1' && k <= '5') {
        ev.preventDefault();
        setView(E.VIEWS[Number(k) - 1]);
      }
    });

    dom.playBtn.addEventListener('click', togglePlay);
    dom.speedSel.addEventListener('change', function () {
      speed = Number(dom.speedSel.value) || 1;
      rescheduleTick();
    });

    dom.tableToggle.addEventListener('click', function () {
      var open = dom.tableWrap.hidden;
      dom.tableWrap.hidden = !open;
      dom.tableToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      dom.tableToggle.textContent = open ? '收起数据表' : '展开数据表';
    });

    $('[data-testid="export-svg"]').addEventListener('click', exportSvg);
    $('[data-testid="export-csv"]').addEventListener('click', exportCsv);
    $('[data-testid="copy-link"]').addEventListener('click', copyLink);

    window.addEventListener('hashchange', onHashChange);
    var resizeTimer = null;
    window.addEventListener('resize', function () {
      if (resizeTimer) clearTimeout(resizeTimer);
      resizeTimer = setTimeout(function () {
        resizeTimer = null;
        measureAndRebuild(false);
      }, 60);
    });
    if (window.matchMedia) {
      var mq = window.matchMedia('(prefers-reduced-motion: reduce)');
      reduced = !!mq.matches;
      var onChange = function (e) {
        reduced = !!e.matches;
        document.body.dataset.reduced = reduced ? 'true' : 'false';
      };
      if (mq.addEventListener) mq.addEventListener('change', onChange);
      else if (mq.addListener) mq.addListener(onChange);
    }
  }

  function init() {
    model = E.buildModel(window.STORY_DATA);
    var parsed = E.parseHash(location.hash, model);
    state = { view: parsed.view, slot: parsed.slot, site: parsed.site };
    cacheDom();
    fillKpis();
    buildLegends();
    buildSlotButtons();
    buildTable();
    buildMarks();
    buildCaps();
    buildLines();
    buildBoardLabels();
    bindEvents();
    applyStateChrome();
    updateReadouts();
    measureAndRebuild(true);
    updateHash();
    updateLive();
    document.body.dataset.ready = 'true';
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
