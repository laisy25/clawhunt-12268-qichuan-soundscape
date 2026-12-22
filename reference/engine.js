// 听城 · 栖川夏至二十四小时声景志 — 纯函数引擎（口径 / 布局 / 深链 / 看点）。
// 不触碰 DOM；可被 reference/app.js 与 Node 自检脚本复用。
// 口径见 brief.md §4 与 input/README.md；所有派生值均从 input/data 的原始字段实时计算。
(function (global) {
  'use strict';

  var VIEWS = ['wave', 'curve', 'spectrum', 'score', 'board'];
  var VIEW_LABELS = { wave: '声纹墙', curve: '声压曲线', spectrum: '声谱图', score: '事件谱', board: '声景榜' };
  var VIEW_SUBTITLES = {
    wave: '8 条站点轨道 × 12 个时段：柱高 = LAeq，横帽 = Lmax，颜色 = 主导事件',
    curve: '8 条站点曲线 × 12 个时段：LAeq 昼夜走势与 55 / 65 dB(A) 阶跃限值',
    spectrum: '时间 × 对数频率：96 段声景的主导频率落在低频 / 中频 / 高频哪一带',
    score: '时段 × 事件类型：8 类主导事件在 24 小时里的分布与事件次数',
    board: '96 段声景按 LAeq 降序：并列同名次、后续跳号，颜色 = 主导事件'
  };
  var VIEW_HINTS = {
    wave: '每根声纹柱高 = LAeq（一段 10 分钟采样）；横帽标出该段 Lmax，柱越高端点越响。',
    curve: '点按站点连线；虚线是随昼夜阶跃的限值（夜间 55 / 昼间 65），严格大于才算超标。',
    spectrum: '纵轴为对数频率 63–6300 Hz；同一时段内 8 个采样点按站点顺序微移，避免完全重叠。',
    score: '行 = 主导事件（按段数降序），列 = 时段；方块面积随事件次数增大，同一时段 8 个点按站点顺序微移。',
    board: '按 LAeq 从高到低排位；并列同名次、后续跳号；条长与 LAeq 成正比，末位是最静的一段。'
  };
  var VIEW_EYEBROWS = {
    wave: '视图 1 / 5 · 声纹墙',
    curve: '视图 2 / 5 · 声压曲线',
    spectrum: '视图 3 / 5 · 声谱图',
    score: '视图 4 / 5 · 事件谱',
    board: '视图 5 / 5 · 声景榜'
  };

  var DURATION = 600;
  var PLAY_MS = 1400;
  var EXPORT_W = 1200;
  var EXPORT_H = 840;
  var STORY_TITLE = '听城 · 栖川夏至二十四小时声景志';
  var STORY_BRAND = '栖川声景实验室 QICHUAN SOUNDSCAPE LAB';
  var STORY_SHORT = '听城';
  var Y_MIN = 30;
  var Y_MAX = 80;
  var F_MIN = 63;
  var F_MAX = 6300;
  var DEFAULT_STATE = { view: 'wave', slot: 10, site: '' };

  // 与 styles.css 同色系；导出 SVG 用内联色，保证独立打开一致。
  var C = {
    bg: '#08111f',
    bg2: '#0b1628',
    panel: '#0d1a2e',
    text: '#eaf1fb',
    textSoft: '#cbd7e8',
    muted: '#8fa1ba',
    faint: '#5f7189',
    grid: 'rgba(148,163,184,0.14)',
    gridSoft: 'rgba(148,163,184,0.08)',
    axis: 'rgba(148,163,184,0.34)',
    band: 'rgba(94,234,212,0.07)',
    bandStroke: 'rgba(94,234,212,0.42)',
    mint: '#5eead4',
    amber: '#fbbf24',
    rose: '#fb7185',
    night: 'rgba(30,41,59,0.62)',
    dawn: 'rgba(56,189,248,0.055)',
    day: 'rgba(251,191,36,0.05)',
    dusk: 'rgba(192,132,252,0.065)'
  };

  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function round1(x) { return Math.floor(x * 10 + 0.5 + 1e-9) / 10; }
  function f(n) { return (Math.round(n * 100) / 100).toString(); }
  function fmt1(x) { return round1(x).toFixed(1); }
  function fmtInt(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function meanLaeq(rows) {
    var sum = 0;
    rows.forEach(function (r) { sum += Math.round(r.laeq * 10); });
    return round1((sum / 10) / rows.length);
  }
  function bandOf(freq) {
    if (freq < 250) return 'low';
    if (freq < 2000) return 'mid';
    return 'high';
  }
  function limitOf(slot) {
    return (slot === 12 || slot <= 3) ? 55.0 : 65.0;
  }
  function partOf(slot) {
    if (slot === 12 || slot <= 3) return 'night';
    if (slot <= 5) return 'dawn';
    if (slot <= 8) return 'day';
    return 'dusk';
  }
  function rowKey(site, slot) { return site + '-h' + pad2(slot); }

  // ======================================================================
  // 模型：原始字段 → 派生口径
  // ======================================================================

  function buildModel(data) {
    var sites = (data.sites || []).map(function (s, i) {
      return { id: s.id, name: s.name, short: s.short, kind: s.kind, color: s.color, blurb: s.blurb, index: i };
    });
    var events = (data.events || []).map(function (e, i) {
      return { id: e.id, name: e.name, short: e.short, color: e.color, desc: e.desc, index: i };
    });
    var slots = ((data.slots || (data.meta && data.meta.slots) || [])).slice().sort(function (a, b) { return a.slot - b.slot; });
    var dayparts = (data.dayparts || []).slice();
    var bands = (data.bands || []).slice();
    var limits = data.limits || { day: { value: 65 }, night: { value: 55 } };

    var siteById = {}, eventById = {}, slotByNum = {};
    sites.forEach(function (s) { siteById[s.id] = s; });
    events.forEach(function (e) { eventById[e.id] = e; });
    slots.forEach(function (s) { slotByNum[s.slot] = s; });

    // 原始行 → 派生行
    var rows = (data.rows || []).map(function (r) {
      var site = siteById[r.site];
      var event = eventById[r.event];
      var slot = slotByNum[r.slot];
      var laeq = Math.round(Number(r.laeq) * 10) / 10;
      var lmax = Math.round(Number(r.lmax) * 10) / 10;
      var freq = Number(r.freq);
      var limit = limitOf(r.slot);
      return {
        key: rowKey(r.site, r.slot),
        site: r.site, slot: r.slot,
        laeq: laeq, lmax: lmax,
        freq: freq, event: r.event, count: Number(r.count),
        delta: (Math.round(lmax * 10) - Math.round(laeq * 10)) / 10,
        band: bandOf(freq),
        part: partOf(r.slot),
        limit: limit,
        exceed: laeq > limit,
        siteName: site ? site.name : r.site,
        siteShort: site ? site.short : r.site,
        siteIdx: site ? site.index : 0,
        siteColor: site ? site.color : C.muted,
        eventName: event ? event.name : r.event,
        eventShort: event ? event.short : '',
        eventColor: event ? event.color : C.muted,
        slotLabel: slot ? slot.label : ('h' + r.slot)
      };
    });

    // 名次：LAeq 降序竞争排名；同值按站点顺序、时段升序排表。
    var boardOrder = rows.slice().sort(function (a, b) {
      return (b.laeq - a.laeq) || (a.siteIdx - b.siteIdx) || (a.slot - b.slot);
    });
    var prevVal = null, prevRank = 0;
    boardOrder.forEach(function (r, i) {
      if (prevVal !== null && r.laeq === prevVal) {
        r.rank = prevRank;
      } else {
        r.rank = i + 1;
        prevVal = r.laeq;
        prevRank = i + 1;
      }
    });
    // 并列组（榜单与看点用）：按名次升序。
    var tieMap = {};
    boardOrder.forEach(function (r) {
      if (!tieMap[r.rank]) tieMap[r.rank] = { rank: r.rank, laeq: r.laeq, rows: [] };
      tieMap[r.rank].rows.push(r);
    });
    var tieGroups = Object.keys(tieMap).map(function (k) { return tieMap[k]; })
      .filter(function (x) { return x.rows.length > 1; })
      .sort(function (a, b) { return a.rank - b.rank; });
    var tieTotal = 0;
    tieGroups.forEach(function (g) { tieTotal += g.rows.length - 1; });

    // 时段内名次（并列同名次）：用于站点档案「本时段第 N 响」。
    slots.forEach(function (sl) {
      var list = rows.filter(function (r) { return r.slot === sl.slot; });
      list.forEach(function (r) {
        r.slotRank = 1 + list.filter(function (x) { return x.laeq > r.laeq; }).length;
      });
    });

    var rowByKey = {};
    rows.forEach(function (r) { rowByKey[r.key] = r; });

    // 事件段数：降序、同数按事件定义顺序；竞争排名。
    var eventCounts = events.map(function (e) {
      return { id: e.id, name: e.name, short: e.short, color: e.color, count: rows.filter(function (r) { return r.event === e.id; }).length, index: e.index };
    }).sort(function (a, b) { return (b.count - a.count) || (a.index - b.index); });
    var evRank = {}, evPrev = null, evPrevRank = 0;
    eventCounts.forEach(function (e, i) {
      if (evPrev !== null && e.count === evPrev) {
        e.rank = evPrevRank;
      } else {
        e.rank = i + 1;
        evPrev = e.count;
        evPrevRank = i + 1;
      }
      evRank[e.id] = e.rank;
    });
    var eventOrder = eventCounts.map(function (e) { return e.id; });
    var eventRankById = {};
    eventOrder.forEach(function (id, i) { eventRankById[id] = i; });

    // 频段段数
    var bandCounts = bands.map(function (b) {
      return { id: b.id, name: b.name, range: b.range, count: rows.filter(function (r) { return r.band === b.id; }).length };
    });

    // 站点聚合
    var bySite = {};
    sites.forEach(function (s) {
      var rs = rows.filter(function (r) { return r.site === s.id; });
      var night = rs.filter(function (r) { return r.part === 'night'; });
      var day = rs.filter(function (r) { return r.part !== 'night'; });
      var sorted = rs.slice().sort(function (a, b) { return (b.laeq - a.laeq) || (a.slot - b.slot); });
      var evCount = {};
      rs.forEach(function (r) { evCount[r.event] = (evCount[r.event] || 0) + 1; });
      var topEvent = null;
      eventCounts.forEach(function (e) {
        if (!topEvent && evCount[e.id]) topEvent = { id: e.id, name: e.name, count: evCount[e.id] };
      });
      bySite[s.id] = {
        site: s,
        rows: rs.slice().sort(function (a, b) { return a.slot - b.slot; }),
        mean: meanLaeq(rs),
        nightMean: meanLaeq(night),
        dayMean: meanLaeq(day),
        max: sorted[0].laeq,
        min: sorted[sorted.length - 1].laeq,
        loudest: sorted[0],
        quietest: sorted[sorted.length - 1],
        exceed: rs.filter(function (r) { return r.exceed; }).length,
        nightExceed: night.filter(function (r) { return r.exceed; }).length,
        dayExceed: day.filter(function (r) { return r.exceed; }).length,
        topEvent: topEvent
      };
    });

    // 时段聚合
    var bySlot = {};
    slots.forEach(function (sl) {
      var rs = rows.filter(function (r) { return r.slot === sl.slot; });
      var sorted = rs.slice().sort(function (a, b) { return (b.laeq - a.laeq) || (a.siteIdx - b.siteIdx); });
      var peak = rs.slice().sort(function (a, b) { return (b.lmax - a.lmax) || (a.siteIdx - b.siteIdx); })[0];
      var bandCount = { low: 0, mid: 0, high: 0 };
      var evCount = {};
      rs.forEach(function (r) { bandCount[r.band] += 1; evCount[r.event] = (evCount[r.event] || 0) + 1; });
      bySlot[sl.slot] = {
        slot: sl.slot,
        rows: rs,
        mean: meanLaeq(rs),
        exceed: rs.filter(function (r) { return r.exceed; }).length,
        loudest: sorted[0],
        quietest: sorted[sorted.length - 1],
        peak: peak,
        bandCount: bandCount,
        eventCount: evCount
      };
    });

    var night = rows.filter(function (r) { return r.part === 'night'; });
    var day = rows.filter(function (r) { return r.part !== 'night'; });
    var loudest = boardOrder[0];
    var quietest = boardOrder[boardOrder.length - 1];
    var peakRow = rows.slice().sort(function (a, b) { return (b.lmax - a.lmax) || (a.siteIdx - b.siteIdx) || (a.slot - b.slot); })[0];
    var maxDeltaRow = rows.slice().sort(function (a, b) { return (b.delta - a.delta) || (a.siteIdx - b.siteIdx) || (a.slot - b.slot); })[0];
    var minDeltaRow = rows.slice().sort(function (a, b) { return (a.delta - b.delta) || (a.siteIdx - b.siteIdx) || (a.slot - b.slot); })[0];
    var hiFreqRow = rows.slice().sort(function (a, b) { return (b.freq - a.freq) || (a.siteIdx - b.siteIdx) || (a.slot - b.slot); })[0];
    var loFreqRow = rows.slice().sort(function (a, b) { return (a.freq - b.freq) || (a.siteIdx - b.siteIdx) || (a.slot - b.slot); })[0];
    var loudSite = sites.slice().sort(function (a, b) { return (bySite[b.id].mean - bySite[a.id].mean) || (a.index - b.index); })[0];
    var quietSite = sites.slice().sort(function (a, b) { return (bySite[a.id].mean - bySite[b.id].mean) || (a.index - b.index); })[0];
    var loudSlot = slots.slice().sort(function (a, b) { return (bySlot[b.slot].mean - bySlot[a.slot].mean) || (a.slot - b.slot); })[0];
    var quietSlot = slots.slice().sort(function (a, b) { return (bySlot[a.slot].mean - bySlot[b.slot].mean) || (a.slot - b.slot); })[0];

    var aggregates = {
      total: rows.length,
      mean: meanLaeq(rows),
      nightMean: meanLaeq(night),
      dayMean: meanLaeq(day),
      max: loudest.laeq,
      min: quietest.laeq,
      maxLmax: peakRow.lmax,
      maxDelta: maxDeltaRow.delta,
      minDelta: minDeltaRow.delta,
      exceed: rows.filter(function (r) { return r.exceed; }).length,
      nightExceed: night.filter(function (r) { return r.exceed; }).length,
      dayExceed: day.filter(function (r) { return r.exceed; }).length,
      hiFreq: hiFreqRow.freq,
      loFreq: loFreqRow.freq,
      loudSite: loudSite.id,
      quietSite: quietSite.id,
      loudSlot: loudSlot.slot,
      quietSlot: quietSlot.slot
    };

    var model = {
      meta: data.meta || {},
      sites: sites,
      events: events,
      slots: slots,
      dayparts: dayparts,
      bands: bands,
      limits: limits,
      rows: rows,
      rowByKey: rowByKey,
      siteById: siteById,
      eventById: eventById,
      slotByNum: slotByNum,
      boardOrder: boardOrder,
      tieGroups: tieGroups,
      tieTotal: tieTotal,
      eventCounts: eventCounts,
      eventOrder: eventOrder,
      eventRankById: eventRankById,
      bandCounts: bandCounts,
      bySite: bySite,
      bySlot: bySlot,
      aggregates: aggregates,
      highlights: {
        loudest: loudest, quietest: quietest, peak: peakRow,
        maxDeltaRow: maxDeltaRow, minDeltaRow: minDeltaRow,
        hiFreqRow: hiFreqRow, loFreqRow: loFreqRow,
        loudSite: loudSite, quietSite: quietSite,
        loudSlot: loudSlot, quietSlot: quietSlot
      },
      kpis: buildKpis({
        aggregates: aggregates,
        loudest: loudest, quietest: quietest, peak: peakRow,
        maxDeltaRow: maxDeltaRow, eventCounts: eventCounts
      })
    };
    return model;
  }

  function buildKpis(x) {
    var ag = x.aggregates;
    var top = x.eventCounts[0];
    var second = x.eventCounts[1];
    var third = x.eventCounts[2];
    return [
      { id: 'mean', label: '全天均值', value: fmt1(ag.mean), unit: 'dB(A)', sub: '夜间 ' + fmt1(ag.nightMean) + ' / 昼间 ' + fmt1(ag.dayMean), testid: 'kpi-mean', subTestid: 'kpi-mean-sub' },
      { id: 'loudest', label: '最响片段', value: fmt1(x.loudest.laeq), unit: 'dB(A)', sub: x.loudest.siteName + ' · ' + x.loudest.slotLabel + ' · ' + x.loudest.eventName, testid: 'kpi-loudest', subTestid: 'kpi-loudest-sub' },
      { id: 'exceed', label: '超标片段', value: String(ag.exceed), unit: '段', sub: '夜间 ' + ag.nightExceed + ' / 昼间 ' + ag.dayExceed + '（严格大于限值）', testid: 'kpi-exceed', subTestid: 'kpi-exceed-sub' },
      { id: 'peak', label: '峰值最高', value: fmt1(x.peak.lmax), unit: 'dB(A)', sub: x.peak.siteName + ' · ' + x.peak.slotLabel + ' · ' + x.peak.eventName + '（Δ' + fmt1(x.maxDeltaRow.delta) + '）', testid: 'kpi-peak', subTestid: 'kpi-peak-sub' },
      { id: 'event', label: '主导事件', value: top.name, unit: top.count + ' 段', sub: second.name + ' ' + second.count + ' / ' + third.name + ' ' + third.count, testid: 'kpi-event', subTestid: 'kpi-event-sub' },
      { id: 'quietest', label: '最静片段', value: fmt1(x.quietest.laeq), unit: 'dB(A)', sub: x.quietest.siteName + ' · ' + x.quietest.slotLabel + ' · ' + x.quietest.eventName, testid: 'kpi-quietest', subTestid: 'kpi-quietest-sub' }
    ];
  }

  // ======================================================================
  // 看点 / 站点档案
  // ======================================================================

  function eventTieText(model) {
    var seen = {};
    var out = [];
    model.eventCounts.forEach(function (e) {
      if (seen[e.count]) return;
      var names = model.eventCounts.filter(function (x) { return x.count === e.count; }).map(function (x) { return x.name; });
      if (names.length > 1) {
        seen[e.count] = true;
        out.push(e.count + ' 段并列（' + names.join('、') + '）');
      }
    });
    return out.join('；');
  }

  function insight(model, state) {
    var slot = state.slot;
    var site = state.site || '';
    var ss = model.bySlot[slot];
    var sl = model.slotByNum[slot];
    var ag = model.aggregates;
    var parts = [];
    if (site) {
      var s = model.siteById[site];
      var row = model.rowByKey[rowKey(site, slot)];
      parts.push('已选「' + s.name + '」：' + sl.label + ' 读数 ' + fmt1(row.laeq) + ' dB(A)（' + row.eventName + '，本时段第 ' + row.slotRank + ' 响，全天第 ' + row.rank + ' 名），全天均值 ' + fmt1(model.bySite[site].mean) + '。');
    }
    parts.push(sl.label + ' 时段均值 ' + fmt1(ss.mean) + ' dB(A)，' + ss.exceed + ' 段超标；' + ss.loudest.siteName + ' ' + fmt1(ss.loudest.laeq) + ' 最响（' + ss.loudest.eventName + '），' + ss.quietest.siteName + ' ' + fmt1(ss.quietest.laeq) + ' 最静。');
    var extra = '';
    if (state.view === 'wave') {
      extra = '声纹柱高 = LAeq（30–80 dB），横帽 = Lmax；本时段峰值最高 ' + fmt1(ss.peak.lmax) + '（' + ss.peak.siteName + ' ' + ss.peak.eventName + '，Δ' + fmt1(ss.peak.delta) + '）。';
    } else if (state.view === 'curve') {
      extra = '全天最闹时段 ' + model.slotByNum[ag.loudSlot].label + '（' + fmt1(model.bySlot[ag.loudSlot].mean) + '），最静 ' + model.slotByNum[ag.quietSlot].label + '（' + fmt1(model.bySlot[ag.quietSlot].mean) + '）；限值线随昼夜在 55 / 65 dB(A) 间阶跃，仅严格大于才算超标。';
    } else if (state.view === 'spectrum') {
      extra = '本时段频段构成：低频 ' + ss.bandCount.low + ' / 中频 ' + ss.bandCount.mid + ' / 高频 ' + ss.bandCount.high + '；全天低频 ' + model.bandCounts[0].count + '、中频 ' + model.bandCounts[1].count + '、高频 ' + model.bandCounts[2].count + ' 段，主导频率 63–6300 Hz 取对数轴。';
    } else if (state.view === 'score') {
      var evs = model.eventCounts.filter(function (e) { return ss.eventCount[e.id]; }).map(function (e) { return e.name + ' ' + ss.eventCount[e.id]; });
      extra = '本时段事件构成：' + evs.join('、') + '；全天' + model.eventCounts[0].name + ' ' + model.eventCounts[0].count + ' 段居首，' + eventTieText(model) + '。';
    } else if (state.view === 'board') {
      var h = model.highlights;
      var top3 = model.boardOrder.slice(0, 3).map(function (r) { return fmt1(r.laeq); }).join(' / ');
      var tg = model.tieGroups;
      var tieBits = tg.slice(0, 2).map(function (g) { return fmt1(g.laeq) + ' ' + g.rows.length + ' 段并列第 ' + g.rank; });
      var biggest = tg.slice().sort(function (a, b) { return (b.rows.length - a.rows.length) || (a.rank - b.rank); })[0];
      if (biggest && tieBits.indexOf(fmt1(biggest.laeq) + ' ' + biggest.rows.length + ' 段并列第 ' + biggest.rank) < 0) {
        tieBits.push(fmt1(biggest.laeq) + ' ' + biggest.rows.length + ' 段并列第 ' + biggest.rank);
      }
      if (tg.length > 2) tieBits.push(fmt1(tg[tg.length - 1].laeq) + ' ' + tg[tg.length - 1].rows.length + ' 段并列第 ' + tg[tg.length - 1].rank);
      extra = '96 段按 LAeq 降序排位：前三 ' + top3 + '；并列 ' + tg.length + ' 组（' + tieBits.join('、') + '）；末位 ' + fmt1(h.quietest.laeq) + '（' + h.quietest.siteName + ' ' + h.quietest.slotLabel + ' ' + h.quietest.eventName + '）。';
    }
    return parts.join('') + extra;
  }

  function siteSummary(model, siteId) {
    var s = model.bySite[siteId];
    if (!s) return null;
    return {
      site: s.site,
      rows: s.rows,
      mean: s.mean,
      nightMean: s.nightMean,
      dayMean: s.dayMean,
      max: s.max,
      min: s.min,
      loudest: s.loudest,
      quietest: s.quietest,
      exceed: s.exceed,
      nightExceed: s.nightExceed,
      dayExceed: s.dayExceed,
      topEvent: s.topEvent
    };
  }

  // ======================================================================
  // 深链
  // ======================================================================

  function buildHash(state) {
    var h = '#view=' + state.view + '&slot=' + state.slot;
    if (state.site) h += '&site=' + state.site;
    return h;
  }

  function parseHash(hash, model) {
    var out = { view: DEFAULT_STATE.view, slot: DEFAULT_STATE.slot, site: '', valid: true, raw: hash || '' };
    var h = String(hash || '').replace(/^#/, '');
    if (!h) return out;
    var seen = {};
    h.split('&').forEach(function (part) {
      var kv = part.split('=');
      if (kv.length !== 2) { out.valid = false; return; }
      var k = kv[0], v = decodeURIComponent(kv[1] || '');
      seen[k] = v;
      if (k === 'view') {
        if (VIEWS.indexOf(v) >= 0) out.view = v; else out.valid = false;
      } else if (k === 'slot') {
        var n = Number(v);
        if (n >= 1 && n <= 12 && Math.floor(n) === n) out.slot = n; else out.valid = false;
      } else if (k === 'site') {
        if (v === '' || model.siteById[v]) out.site = v; else out.valid = false;
      } else {
        out.valid = false;
      }
    });
    return out;
  }

  // ======================================================================
  // 形状与布局
  // ======================================================================

  function markPath(x, y, w, h, r) {
    if (!(w > 0) || !(h > 0)) return 'M0 0';
    var rr = Math.max(0, Math.min(r || 0, w / 2, h / 2));
    if (rr <= 0.01) {
      return 'M' + f(x) + ' ' + f(y) + 'H' + f(x + w) + 'V' + f(y + h) + 'H' + f(x) + 'Z';
    }
    var k = 0.5522847498307936 * rr;
    return 'M' + f(x + rr) + ' ' + f(y) +
      'H' + f(x + w - rr) +
      'C' + f(x + w - rr + k) + ' ' + f(y) + ' ' + f(x + w) + ' ' + f(y + rr - k) + ' ' + f(x + w) + ' ' + f(y + rr) +
      'V' + f(y + h - rr) +
      'C' + f(x + w) + ' ' + f(y + h - rr + k) + ' ' + f(x + w - rr + k) + ' ' + f(y + h) + ' ' + f(x + w - rr) + ' ' + f(y + h) +
      'H' + f(x + rr) +
      'C' + f(x + rr - k) + ' ' + f(y + h) + ' ' + f(x) + ' ' + f(y + h - rr + k) + ' ' + f(x) + ' ' + f(y + h - rr) +
      'V' + f(y + rr) +
      'C' + f(x) + ' ' + f(y + rr - k) + ' ' + f(x + rr - k) + ' ' + f(y) + ' ' + f(x + rr) + ' ' + f(y) + 'Z';
  }

  function defaultGeom() {
    return {
      marks: {},
      caps: {},
      lines: {},
      boardLabels: {},
      band: { x: 0, y: 0, w: 0, h: 0, opacity: 0 },
      viewOpacity: {},
      axes: {}
    };
  }

  function markOpacity(row, state) {
    if (state.site) return row.site === state.site ? 1 : 0.22;
    if (state.view === 'board') return 1;
    return row.slot === state.slot ? 1 : 0.62;
  }

  /* 目标布局。opts: {compact, padTop, padBottom}
   * marks/caps/boardLabels 覆盖全部 96 个 key；lines 覆盖全部 8 个站点；
   * axes 覆盖全部 5 个视图（供静态层与测试读取）。 */
  function layout(model, state, W, H, opts) {
    opts = opts || {};
    var compact = !!opts.compact;
    var view = state.view;
    var slot = state.slot;
    var selSite = state.site || '';
    var g = defaultGeom();
    var marks = g.marks, caps = g.caps, lines = g.lines, boardLabels = g.boardLabels;

    var top = opts.padTop != null ? opts.padTop : (compact ? 52 : 64);
    var bottom = H - (opts.padBottom != null ? opts.padBottom : (compact ? 36 : 44));
    var left = compact ? 42 : 64;
    var right = W - (compact ? 10 : 24);
    var y0 = top, y1 = bottom;
    var colW = (right - left) / 12;
    var slotLeft = function (s) { return left + (s - 1) * colW; };
    var slotCx = function (s) { return left + (s - 0.5) * colW; };
    var yOf = function (v) { return y1 - clamp((v - Y_MIN) / (Y_MAX - Y_MIN), 0, 1) * (y1 - y0); };
    var yOfF = function (freq) { return y1 - clamp(Math.log(freq / F_MIN) / Math.log(F_MAX / F_MIN), 0, 1) * (y1 - y0); };
    var subStep = Math.min(compact ? 3.0 : 9.0, colW * 0.105);

    // 默认几何（全部 key 兜底）
    model.rows.forEach(function (r) {
      marks[r.key] = { x: 0, y: 0, w: 0, h: 0, r: 0, opacity: 0 };
      caps[r.key] = { cx: 0, cy: 0, halfW: 0, topY: 0, botY: 0, opacity: 0 };
      boardLabels[r.key] = { x: 0, y: 0, sx: 0, dx: 0, opacity: 0 };
    });
    model.sites.forEach(function (s) { lines[s.id] = { opacity: 0, width: 1.8 }; });

    // ---------- 通用静态轴：时段段、时段刻度 ----------
    var daypartBands = [];
    (function () {
      var segs = [
        { part: 'night', name: '夜', range: '00–06', from: 1, to: 3 },
        { part: 'dawn', name: '晨', range: '06–10', from: 4, to: 5 },
        { part: 'day', name: '昼', range: '10–16', from: 6, to: 8 },
        { part: 'dusk', name: '暮', range: '16–22', from: 9, to: 11 },
        { part: 'night', name: '夜', range: '22–24', from: 12, to: 12 }
      ];
      segs.forEach(function (s) {
        daypartBands.push({
          part: s.part, name: s.name, range: s.range,
          x: slotLeft(s.from), w: slotLeft(s.to + 1) - slotLeft(s.from),
          tone: C[s.part]
        });
      });
    })();
    var slotTicks = model.slots.map(function (s) {
      return { slot: s.slot, x: slotCx(s.slot), label: s.label, short: s.short, part: s.part };
    });

    // ---------- wave 轴 ----------
    var laneBand = (y1 - y0) / 8;
    var lanes = model.sites.map(function (s, i) {
      var laneTop = y0 + i * laneBand;
      return { site: s.id, name: s.name, short: s.short, color: s.color, y: laneTop, cy: laneTop + laneBand / 2, h: laneBand, mean: model.bySite[s.id].mean };
    });
    g.axes.wave = { plot: { x0: left, x1: right, y0: y0, y1: y1 }, lanes: lanes, dayparts: daypartBands, slotTicks: slotTicks, compact: compact };

    // ---------- curve 轴 ----------
    var yTicks = [30, 40, 50, 60, 70, 80].map(function (v) { return { v: v, y: yOf(v), label: String(v) }; });
    var y55 = yOf(55), y65 = yOf(65);
    var threshold = {
      d: 'M' + f(left) + ' ' + f(y55) + 'H' + f(slotLeft(4)) + 'V' + f(y65) + 'H' + f(slotLeft(12)) + 'V' + f(y55) + 'H' + f(right),
      y55: y55, y65: y65,
      labels: [
        { x: left + (compact ? 4 : 6), y: y55 - (compact ? 6 : 8), text: compact ? '夜 55' : '夜间限值 55', anchor: 'start' },
        { x: slotLeft(4) + (compact ? 4 : 6), y: y65 - (compact ? 6 : 8), text: compact ? '昼 65' : '昼间限值 65', anchor: 'start' },
        { x: slotLeft(12) + (compact ? 4 : 6), y: y55 - (compact ? 6 : 8), text: compact ? '夜 55' : '夜间 55', anchor: 'start' }
      ]
    };
    g.axes.curve = { plot: { x0: left, x1: right, y0: y0, y1: y1 }, yTicks: yTicks, xTicks: slotTicks, dayparts: daypartBands, threshold: threshold, compact: compact };

    // ---------- spectrum 轴 ----------
    var freqTicks = [63, 125, 250, 500, 1000, 2000, 4000, 6300].map(function (fq) {
      var lab = fq >= 1000 ? (fq === 6300 ? '6.3k' : (fq / 1000) + 'k') : String(fq);
      return { f: fq, y: yOfF(fq), label: lab };
    });
    var y250 = yOfF(250), y2000 = yOfF(2000);
    var specBands = [
      { id: 'high', name: '高频', range: '≥2000 Hz', y: y0, h: Math.max(0, y2000 - y0) },
      { id: 'mid', name: '中频', range: '250–2000 Hz', y: y2000, h: Math.max(0, y250 - y2000) },
      { id: 'low', name: '低频', range: '<250 Hz', y: y250, h: Math.max(0, y1 - y250) }
    ];
    g.axes.spectrum = { plot: { x0: left, x1: right, y0: y0, y1: y1 }, freqTicks: freqTicks, bands: specBands, xTicks: slotTicks, dayparts: daypartBands, compact: compact };

    // ---------- score 轴 ----------
    var rowH = (y1 - y0) / 8;
    var scoreRows = model.eventOrder.map(function (id, i) {
      var ev = model.eventById[id];
      var ec = model.eventCounts.filter(function (x) { return x.id === id; })[0];
      return { event: id, name: ev.name, short: ev.short, color: ev.color, count: ec.count, rank: ec.rank, y: y0 + i * rowH, cy: y0 + (i + 0.5) * rowH, h: rowH };
    });
    g.axes.score = { plot: { x0: left, x1: right, y0: y0, y1: y1 }, rows: scoreRows, xTicks: slotTicks, dayparts: daypartBands, compact: compact };

    // ---------- board 轴 ----------
    var boardCols = compact ? 4 : 3;
    var boardRows = compact ? 24 : 32;
    var boardGap = compact ? 8 : 18;
    var bx0 = compact ? 10 : 28;
    var bx1 = W - (compact ? 10 : 26);
    var boardCw = (bx1 - bx0 - (boardCols - 1) * boardGap) / boardCols;
    var boardRh = (y1 - y0) / boardRows;
    g.axes.board = { plot: { x0: bx0, x1: bx1, y0: y0, y1: y1 }, cols: boardCols, rows: boardRows, gap: boardGap, colW: boardCw, rowH: boardRh, compact: compact };

    // ---------- 标记几何 ----------
    if (view === 'wave') {
      var laneH = laneBand * (compact ? 0.72 : 0.76);
      var barW = Math.min(compact ? 7 : 18, colW * (compact ? 0.30 : 0.32));
      model.sites.forEach(function (s, i) {
        var cy = y0 + (i + 0.5) * laneBand;
        model.slots.forEach(function (sl) {
          var r = model.rowByKey[rowKey(s.id, sl.slot)];
          var v = clamp((r.laeq - Y_MIN) / (Y_MAX - Y_MIN), 0, 1);
          var h = Math.max(compact ? 3 : 4, v * laneH);
          var cx = slotCx(sl.slot);
          marks[r.key] = { x: cx - barW / 2, y: cy - h / 2, w: barW, h: h, r: Math.min(barW / 2, h / 2), opacity: markOpacity(r, state) };
          var peakHalf = Math.max(3, clamp((r.lmax - Y_MIN) / (Y_MAX - Y_MIN), 0, 1) * laneH / 2 + 1.2);
          caps[r.key] = { cx: cx, cy: cy, halfW: barW / 2 + (compact ? 3 : 5), topY: cy - peakHalf, botY: cy + peakHalf, opacity: 1 };
        });
      });
    } else if (view === 'curve') {
      var radC = compact ? 3.0 : 4.6;
      model.rows.forEach(function (r) {
        var cx = slotCx(r.slot), cy = yOf(r.laeq);
        marks[r.key] = { x: cx - radC, y: cy - radC, w: 2 * radC, h: 2 * radC, r: radC, opacity: markOpacity(r, state) };
      });
      model.sites.forEach(function (s) {
        var sel = selSite && s.id === selSite;
        lines[s.id] = { opacity: selSite ? (sel ? 1 : 0.16) : 0.68, width: sel ? 3.0 : 1.8 };
      });
    } else if (view === 'spectrum') {
      model.rows.forEach(function (r) {
        var cx = slotCx(r.slot) + (r.siteIdx - 3.5) * subStep;
        var cy = yOfF(r.freq);
        var rad = compact ? (2.2 + (r.laeq - 34) / 43 * 2.0) : (3.8 + (r.laeq - 34) / 43 * 3.6);
        marks[r.key] = { x: cx - rad, y: cy - rad, w: 2 * rad, h: 2 * rad, r: rad, opacity: markOpacity(r, state) };
      });
    } else if (view === 'score') {
      model.rows.forEach(function (r) {
        var i = model.eventRankById[r.event];
        var cy = y0 + (i + 0.5) * rowH;
        var cx = slotCx(r.slot) + (r.siteIdx - 3.5) * subStep;
        var rad = compact ? (2.0 + 2.8 * Math.sqrt(r.count / 64)) : (3.0 + 4.2 * Math.sqrt(r.count / 64));
        marks[r.key] = { x: cx - rad, y: cy - rad, w: 2 * rad, h: 2 * rad, r: Math.min(rad, 3.2), opacity: markOpacity(r, state) };
      });
    } else if (view === 'board') {
      var rankW = compact ? 14 : 24;
      var dbW = compact ? 0 : 54;
      var barBase = compact ? 6 : 10;
      var barMax = boardCw - rankW - dbW - barBase - (compact ? 4 : 8);
      var barH = compact ? Math.min(7, boardRh * 0.56) : Math.min(13, boardRh * 0.56);
      model.boardOrder.forEach(function (r, idx) {
        var c = Math.floor(idx / boardRows);
        var i = idx % boardRows;
        var colX = bx0 + c * (boardCw + boardGap);
        var cy = y0 + (i + 0.5) * boardRh;
        var bw = Math.max(compact ? 8 : 12, barBase + clamp((r.laeq - Y_MIN) / (Y_MAX - Y_MIN), 0, 1) * barMax);
        var bxx = colX + rankW;
        marks[r.key] = { x: bxx, y: cy - barH / 2, w: bw, h: barH, r: Math.min(barH / 2, 3), opacity: markOpacity(r, state) };
        boardLabels[r.key] = {
          x: colX + rankW - (compact ? 3 : 5), y: cy + (compact ? 2.6 : 3.6),
          sx: bxx + 6, dx: bxx + bw + 6, opacity: 1
        };
      });
    }

    // 非 wave 视图：峰值帽收拢到标记中心并淡出。
    if (view !== 'wave') {
      model.rows.forEach(function (r) {
        var m = marks[r.key];
        var cx = m.x + m.w / 2, cy = m.y + m.h / 2;
        caps[r.key] = { cx: cx, cy: cy, halfW: 0, topY: cy, botY: cy, opacity: 0 };
      });
    }
    // 非 board 视图：榜单标签收拢到标记中心并淡出。
    if (view !== 'board') {
      model.rows.forEach(function (r) {
        var m = marks[r.key];
        var cx = m.x + m.w / 2, cy = m.y + m.h / 2;
        boardLabels[r.key] = { x: cx, y: cy, sx: cx, dx: cx, opacity: 0 };
      });
    }

    // 选中时段色带：时间类视图显示；榜单视图保持位置但淡出。
    g.band = { x: slotLeft(slot), y: y0 - (compact ? 6 : 8), w: colW, h: (y1 - y0) + (compact ? 12 : 16), opacity: view === 'board' ? 0 : 1 };

    VIEWS.forEach(function (v) { g.viewOpacity[v] = v === view ? 1 : 0; });
    return g;
  }

  function cloneAnim(layoutObj) {
    var out = { marks: {}, caps: {}, lines: {}, boardLabels: {}, band: { x: 0, y: 0, w: 0, h: 0, opacity: 0 }, viewOpacity: {} };
    Object.keys(layoutObj.marks).forEach(function (k) {
      var m = layoutObj.marks[k];
      out.marks[k] = { x: m.x, y: m.y, w: m.w, h: m.h, r: m.r, opacity: m.opacity };
    });
    Object.keys(layoutObj.caps).forEach(function (k) {
      var c = layoutObj.caps[k];
      out.caps[k] = { cx: c.cx, cy: c.cy, halfW: c.halfW, topY: c.topY, botY: c.botY, opacity: c.opacity };
    });
    Object.keys(layoutObj.boardLabels).forEach(function (k) {
      var b = layoutObj.boardLabels[k];
      out.boardLabels[k] = { x: b.x, y: b.y, sx: b.sx, dx: b.dx, opacity: b.opacity };
    });
    Object.keys(layoutObj.lines).forEach(function (id) {
      out.lines[id] = { opacity: layoutObj.lines[id].opacity, width: layoutObj.lines[id].width };
    });
    out.band = { x: layoutObj.band.x, y: layoutObj.band.y, w: layoutObj.band.w, h: layoutObj.band.h, opacity: layoutObj.band.opacity };
    VIEWS.forEach(function (v) { out.viewOpacity[v] = layoutObj.viewOpacity[v]; });
    return out;
  }

  function lerp(a, b, t) { return a + (b - a) * t; }

  function lerpAnim(a, b, t) {
    var out = { marks: {}, caps: {}, lines: {}, boardLabels: {}, band: { x: 0, y: 0, w: 0, h: 0, opacity: 0 }, viewOpacity: {} };
    Object.keys(b.marks).forEach(function (k) {
      var ma = a.marks[k], mb = b.marks[k];
      out.marks[k] = {
        x: lerp(ma.x, mb.x, t), y: lerp(ma.y, mb.y, t), w: lerp(ma.w, mb.w, t),
        h: lerp(ma.h, mb.h, t), r: lerp(ma.r, mb.r, t), opacity: lerp(ma.opacity, mb.opacity, t)
      };
    });
    Object.keys(b.caps).forEach(function (k) {
      var ca = a.caps[k], cb = b.caps[k];
      out.caps[k] = {
        cx: lerp(ca.cx, cb.cx, t), cy: lerp(ca.cy, cb.cy, t), halfW: lerp(ca.halfW, cb.halfW, t),
        topY: lerp(ca.topY, cb.topY, t), botY: lerp(ca.botY, cb.botY, t), opacity: lerp(ca.opacity, cb.opacity, t)
      };
    });
    Object.keys(b.boardLabels).forEach(function (k) {
      var la = a.boardLabels[k], lb = b.boardLabels[k];
      out.boardLabels[k] = {
        x: lerp(la.x, lb.x, t), y: lerp(la.y, lb.y, t),
        sx: lerp(la.sx, lb.sx, t), dx: lerp(la.dx, lb.dx, t), opacity: lerp(la.opacity, lb.opacity, t)
      };
    });
    Object.keys(b.lines).forEach(function (id) {
      out.lines[id] = { opacity: lerp(a.lines[id].opacity, b.lines[id].opacity, t), width: lerp(a.lines[id].width, b.lines[id].width, t) };
    });
    ['x', 'y', 'w', 'h', 'opacity'].forEach(function (k) { out.band[k] = lerp(a.band[k], b.band[k], t); });
    VIEWS.forEach(function (v) { out.viewOpacity[v] = lerp(a.viewOpacity[v], b.viewOpacity[v], t); });
    return out;
  }

  var api = {
    VIEWS: VIEWS, VIEW_LABELS: VIEW_LABELS, VIEW_SUBTITLES: VIEW_SUBTITLES, VIEW_HINTS: VIEW_HINTS,
    VIEW_EYEBROWS: VIEW_EYEBROWS,
    DURATION: DURATION, PLAY_MS: PLAY_MS, EXPORT_W: EXPORT_W, EXPORT_H: EXPORT_H,
    STORY_TITLE: STORY_TITLE, STORY_BRAND: STORY_BRAND, STORY_SHORT: STORY_SHORT,
    Y_MIN: Y_MIN, Y_MAX: Y_MAX, F_MIN: F_MIN, F_MAX: F_MAX,
    DEFAULT_STATE: DEFAULT_STATE, C: C,
    pad2: pad2, round1: round1, fmt1: fmt1, fmtInt: fmtInt, clamp: clamp, f: f,
    bandOf: bandOf, limitOf: limitOf, partOf: partOf, rowKey: rowKey,
    buildModel: buildModel, insight: insight, siteSummary: siteSummary,
    buildHash: buildHash, parseHash: parseHash,
    markPath: markPath, layout: layout, cloneAnim: cloneAnim, lerpAnim: lerpAnim, markOpacity: markOpacity
  };

  global.SOUND_ENGINE = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
