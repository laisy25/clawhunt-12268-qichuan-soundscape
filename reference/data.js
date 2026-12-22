// 由 input/generate.py 生成；请勿手改。
// 原始字段：site / slot / laeq / lmax（dB(A)）/ freq（Hz）/ event / count；
// 峰均差、频段、时段段、限值、超标、名次、站点/时段均值由 reference/engine.js 按 brief.md §4 推导。
window.STORY_DATA = {
  "meta": {
    "story": "听城 · 栖川夏至二十四小时声景志",
    "publisher": "栖川声景实验室 QICHUAN SOUNDSCAPE LAB（虚构）",
    "date": "2026-06-21",
    "range": "2026-06-21 00:00–24:00（夏至）",
    "unit": "dB(A)",
    "sample": "每时段 10 分钟采样窗",
    "sites": 8,
    "events": 8,
    "slots": 12,
    "limits": {
      "day": 65.0,
      "night": 55.0,
      "daySlots": [
        4,
        5,
        6,
        7,
        8,
        9,
        10,
        11
      ],
      "nightSlots": [
        12,
        1,
        2,
        3
      ]
    },
    "bands": [
      {
        "id": "low",
        "name": "低频",
        "range": "<250 Hz"
      },
      {
        "id": "mid",
        "name": "中频",
        "range": "250–2000 Hz"
      },
      {
        "id": "high",
        "name": "高频",
        "range": "≥2000 Hz"
      }
    ],
    "note": "全部站点、声景读数与事件均为虚构合成，仅用于出题与评测；不含任何真实录音、位置或个人信息。",
    "seed_note": "固定常量表（非随机）；本文件即唯一数据源"
  },
  "sites": [
    {
      "id": "s1",
      "name": "山脚竹径",
      "short": "竹径",
      "kind": "山径",
      "color": "#5eead4",
      "blurb": "城市边缘的竹径，白天有鸟，入夜只剩虫鸣与风叶。"
    },
    {
      "id": "s2",
      "name": "江堤步道",
      "short": "江堤",
      "kind": "滨江",
      "color": "#67e8f9",
      "blurb": "江水拍岸，晨跑者的脚步和鸟鸣一起醒来。"
    },
    {
      "id": "s3",
      "name": "河畔球场",
      "short": "球场",
      "kind": "社区",
      "color": "#7dd3fc",
      "blurb": "白天是球场，入夜是邻里人声与一场露天音乐。"
    },
    {
      "id": "s4",
      "name": "梧桐巷口",
      "short": "巷口",
      "kind": "老街",
      "color": "#93c5fd",
      "blurb": "梧桐树下的巷口，一天到晚都有人经过。"
    },
    {
      "id": "s5",
      "name": "老城早市",
      "short": "早市",
      "kind": "市集",
      "color": "#c4b5fd",
      "blurb": "清晨五点开秤，人声把整条街叫醒。"
    },
    {
      "id": "s6",
      "name": "石桥码头",
      "short": "码头",
      "kind": "码头",
      "color": "#f0abfc",
      "blurb": "石桥下的水声，和码头上的装卸声叠在一起。"
    },
    {
      "id": "s7",
      "name": "夜航渡口",
      "short": "渡口",
      "kind": "渡口",
      "color": "#fda4af",
      "blurb": "末班渡船靠岸，音乐、人声和晚风一起靠岸。"
    },
    {
      "id": "s8",
      "name": "环线立交",
      "short": "立交",
      "kind": "交通",
      "color": "#fdba74",
      "blurb": "车流昼夜不息，午后还有一段施工的高峰值。"
    }
  ],
  "events": [
    {
      "id": "traffic",
      "name": "车流",
      "short": "车",
      "color": "#ff6b6b",
      "desc": "机动车通行、怠速与鸣笛"
    },
    {
      "id": "voices",
      "name": "人声",
      "short": "人",
      "color": "#fbbf24",
      "desc": "交谈、叫卖、呼喊与人群"
    },
    {
      "id": "insects",
      "name": "虫鸣",
      "short": "虫",
      "color": "#2dd4bf",
      "desc": "蟋蟀、蝉与夜间鸣虫"
    },
    {
      "id": "water",
      "name": "水声",
      "short": "水",
      "color": "#38bdf8",
      "desc": "江流、拍岸与码头水声"
    },
    {
      "id": "birds",
      "name": "鸟鸣",
      "short": "鸟",
      "color": "#a3e635",
      "desc": "晨昏鸟类的鸣叫"
    },
    {
      "id": "construction",
      "name": "施工",
      "short": "工",
      "color": "#fb923c",
      "desc": "机械作业、敲击与短时高尖峰"
    },
    {
      "id": "music",
      "name": "音乐",
      "short": "乐",
      "color": "#c084fc",
      "desc": "露天演出、店铺与渡口播放的音乐"
    },
    {
      "id": "wind",
      "name": "风叶",
      "short": "风",
      "color": "#cbd5e1",
      "desc": "风穿过竹叶、梧桐与旗绳"
    }
  ],
  "slots": [
    {
      "slot": 1,
      "key": "h01",
      "label": "00–02",
      "short": "00",
      "start": "00:00",
      "end": "02:00",
      "part": "night"
    },
    {
      "slot": 2,
      "key": "h02",
      "label": "02–04",
      "short": "02",
      "start": "02:00",
      "end": "04:00",
      "part": "night"
    },
    {
      "slot": 3,
      "key": "h03",
      "label": "04–06",
      "short": "04",
      "start": "04:00",
      "end": "06:00",
      "part": "night"
    },
    {
      "slot": 4,
      "key": "h04",
      "label": "06–08",
      "short": "06",
      "start": "06:00",
      "end": "08:00",
      "part": "dawn"
    },
    {
      "slot": 5,
      "key": "h05",
      "label": "08–10",
      "short": "08",
      "start": "08:00",
      "end": "10:00",
      "part": "dawn"
    },
    {
      "slot": 6,
      "key": "h06",
      "label": "10–12",
      "short": "10",
      "start": "10:00",
      "end": "12:00",
      "part": "day"
    },
    {
      "slot": 7,
      "key": "h07",
      "label": "12–14",
      "short": "12",
      "start": "12:00",
      "end": "14:00",
      "part": "day"
    },
    {
      "slot": 8,
      "key": "h08",
      "label": "14–16",
      "short": "14",
      "start": "14:00",
      "end": "16:00",
      "part": "day"
    },
    {
      "slot": 9,
      "key": "h09",
      "label": "16–18",
      "short": "16",
      "start": "16:00",
      "end": "18:00",
      "part": "dusk"
    },
    {
      "slot": 10,
      "key": "h10",
      "label": "18–20",
      "short": "18",
      "start": "18:00",
      "end": "20:00",
      "part": "dusk"
    },
    {
      "slot": 11,
      "key": "h11",
      "label": "20–22",
      "short": "20",
      "start": "20:00",
      "end": "22:00",
      "part": "dusk"
    },
    {
      "slot": 12,
      "key": "h12",
      "label": "22–24",
      "short": "22",
      "start": "22:00",
      "end": "24:00",
      "part": "night"
    }
  ],
  "dayparts": [
    {
      "id": "night",
      "name": "夜",
      "range": "22:00–06:00",
      "slots": [
        12,
        1,
        2,
        3
      ],
      "tone": "#0b1526"
    },
    {
      "id": "dawn",
      "name": "晨",
      "range": "06:00–10:00",
      "slots": [
        4,
        5
      ],
      "tone": "#102030"
    },
    {
      "id": "day",
      "name": "昼",
      "range": "10:00–16:00",
      "slots": [
        6,
        7,
        8
      ],
      "tone": "#13263a"
    },
    {
      "id": "dusk",
      "name": "暮",
      "range": "16:00–22:00",
      "slots": [
        9,
        10,
        11
      ],
      "tone": "#1b2038"
    }
  ],
  "limits": {
    "day": {
      "value": 65.0,
      "slots": [
        4,
        5,
        6,
        7,
        8,
        9,
        10,
        11
      ],
      "label": "昼间限值 65"
    },
    "night": {
      "value": 55.0,
      "slots": [
        12,
        1,
        2,
        3
      ],
      "label": "夜间限值 55"
    }
  },
  "bands": [
    {
      "id": "low",
      "name": "低频",
      "range": "<250 Hz",
      "max": 250
    },
    {
      "id": "mid",
      "name": "中频",
      "range": "250–2000 Hz",
      "max": 2000
    },
    {
      "id": "high",
      "name": "高频",
      "range": "≥2000 Hz",
      "max": null
    }
  ],
  "rows": [
    {
      "site": "s1",
      "slot": 1,
      "laeq": 38.6,
      "lmax": 41.8,
      "freq": 4000,
      "event": "insects",
      "count": 18
    },
    {
      "site": "s1",
      "slot": 2,
      "laeq": 36.4,
      "lmax": 39.2,
      "freq": 6300,
      "event": "insects",
      "count": 24
    },
    {
      "site": "s1",
      "slot": 3,
      "laeq": 34.2,
      "lmax": 36.4,
      "freq": 5000,
      "event": "insects",
      "count": 21
    },
    {
      "site": "s1",
      "slot": 4,
      "laeq": 46.8,
      "lmax": 51.4,
      "freq": 3150,
      "event": "birds",
      "count": 16
    },
    {
      "site": "s1",
      "slot": 5,
      "laeq": 49.2,
      "lmax": 54.2,
      "freq": 2500,
      "event": "birds",
      "count": 19
    },
    {
      "site": "s1",
      "slot": 6,
      "laeq": 45.6,
      "lmax": 49.8,
      "freq": 1000,
      "event": "wind",
      "count": 9
    },
    {
      "site": "s1",
      "slot": 7,
      "laeq": 43.8,
      "lmax": 47.4,
      "freq": 800,
      "event": "wind",
      "count": 7
    },
    {
      "site": "s1",
      "slot": 8,
      "laeq": 42.4,
      "lmax": 46.0,
      "freq": 1250,
      "event": "wind",
      "count": 8
    },
    {
      "site": "s1",
      "slot": 9,
      "laeq": 47.6,
      "lmax": 52.8,
      "freq": 2000,
      "event": "birds",
      "count": 14
    },
    {
      "site": "s1",
      "slot": 10,
      "laeq": 48.4,
      "lmax": 53.6,
      "freq": 2500,
      "event": "birds",
      "count": 12
    },
    {
      "site": "s1",
      "slot": 11,
      "laeq": 44.2,
      "lmax": 48.0,
      "freq": 4000,
      "event": "insects",
      "count": 13
    },
    {
      "site": "s1",
      "slot": 12,
      "laeq": 40.8,
      "lmax": 44.6,
      "freq": 5000,
      "event": "insects",
      "count": 15
    },
    {
      "site": "s2",
      "slot": 1,
      "laeq": 44.2,
      "lmax": 48.0,
      "freq": 250,
      "event": "water",
      "count": 12
    },
    {
      "site": "s2",
      "slot": 2,
      "laeq": 42.6,
      "lmax": 46.4,
      "freq": 200,
      "event": "water",
      "count": 10
    },
    {
      "site": "s2",
      "slot": 3,
      "laeq": 41.8,
      "lmax": 45.4,
      "freq": 160,
      "event": "water",
      "count": 11
    },
    {
      "site": "s2",
      "slot": 4,
      "laeq": 52.4,
      "lmax": 57.6,
      "freq": 3150,
      "event": "birds",
      "count": 15
    },
    {
      "site": "s2",
      "slot": 5,
      "laeq": 55.8,
      "lmax": 61.0,
      "freq": 2500,
      "event": "birds",
      "count": 18
    },
    {
      "site": "s2",
      "slot": 6,
      "laeq": 53.2,
      "lmax": 57.4,
      "freq": 630,
      "event": "wind",
      "count": 8
    },
    {
      "site": "s2",
      "slot": 7,
      "laeq": 52.6,
      "lmax": 56.8,
      "freq": 800,
      "event": "wind",
      "count": 7
    },
    {
      "site": "s2",
      "slot": 8,
      "laeq": 54.8,
      "lmax": 58.6,
      "freq": 1000,
      "event": "construction",
      "count": 10
    },
    {
      "site": "s2",
      "slot": 9,
      "laeq": 58.4,
      "lmax": 62.8,
      "freq": 500,
      "event": "voices",
      "count": 17
    },
    {
      "site": "s2",
      "slot": 10,
      "laeq": 57.2,
      "lmax": 61.4,
      "freq": 630,
      "event": "voices",
      "count": 20
    },
    {
      "site": "s2",
      "slot": 11,
      "laeq": 49.6,
      "lmax": 53.8,
      "freq": 100,
      "event": "traffic",
      "count": 13
    },
    {
      "site": "s2",
      "slot": 12,
      "laeq": 46.4,
      "lmax": 50.2,
      "freq": 125,
      "event": "water",
      "count": 9
    },
    {
      "site": "s3",
      "slot": 1,
      "laeq": 46.8,
      "lmax": 49.8,
      "freq": 4000,
      "event": "insects",
      "count": 8
    },
    {
      "site": "s3",
      "slot": 2,
      "laeq": 44.6,
      "lmax": 47.6,
      "freq": 4000,
      "event": "insects",
      "count": 7
    },
    {
      "site": "s3",
      "slot": 3,
      "laeq": 43.2,
      "lmax": 46.4,
      "freq": 5000,
      "event": "insects",
      "count": 6
    },
    {
      "site": "s3",
      "slot": 4,
      "laeq": 54.6,
      "lmax": 58.2,
      "freq": 3150,
      "event": "birds",
      "count": 13
    },
    {
      "site": "s3",
      "slot": 5,
      "laeq": 58.2,
      "lmax": 62.4,
      "freq": 800,
      "event": "voices",
      "count": 15
    },
    {
      "site": "s3",
      "slot": 6,
      "laeq": 57.4,
      "lmax": 61.8,
      "freq": 160,
      "event": "construction",
      "count": 12
    },
    {
      "site": "s3",
      "slot": 7,
      "laeq": 60.8,
      "lmax": 65.2,
      "freq": 1000,
      "event": "voices",
      "count": 11
    },
    {
      "site": "s3",
      "slot": 8,
      "laeq": 62.4,
      "lmax": 66.8,
      "freq": 125,
      "event": "traffic",
      "count": 16
    },
    {
      "site": "s3",
      "slot": 9,
      "laeq": 66.2,
      "lmax": 71.2,
      "freq": 630,
      "event": "voices",
      "count": 28
    },
    {
      "site": "s3",
      "slot": 10,
      "laeq": 63.8,
      "lmax": 68.2,
      "freq": 250,
      "event": "music",
      "count": 21
    },
    {
      "site": "s3",
      "slot": 11,
      "laeq": 52.4,
      "lmax": 56.6,
      "freq": 100,
      "event": "traffic",
      "count": 11
    },
    {
      "site": "s3",
      "slot": 12,
      "laeq": 48.6,
      "lmax": 51.8,
      "freq": 4000,
      "event": "insects",
      "count": 5
    },
    {
      "site": "s4",
      "slot": 1,
      "laeq": 48.4,
      "lmax": 51.6,
      "freq": 3150,
      "event": "insects",
      "count": 6
    },
    {
      "site": "s4",
      "slot": 2,
      "laeq": 46.2,
      "lmax": 49.4,
      "freq": 4000,
      "event": "insects",
      "count": 5
    },
    {
      "site": "s4",
      "slot": 3,
      "laeq": 45.8,
      "lmax": 48.8,
      "freq": 4000,
      "event": "insects",
      "count": 5
    },
    {
      "site": "s4",
      "slot": 4,
      "laeq": 58.6,
      "lmax": 63.0,
      "freq": 2500,
      "event": "birds",
      "count": 14
    },
    {
      "site": "s4",
      "slot": 5,
      "laeq": 62.4,
      "lmax": 66.8,
      "freq": 800,
      "event": "voices",
      "count": 19
    },
    {
      "site": "s4",
      "slot": 6,
      "laeq": 60.2,
      "lmax": 64.2,
      "freq": 200,
      "event": "traffic",
      "count": 15
    },
    {
      "site": "s4",
      "slot": 7,
      "laeq": 61.6,
      "lmax": 65.8,
      "freq": 1000,
      "event": "voices",
      "count": 13
    },
    {
      "site": "s4",
      "slot": 8,
      "laeq": 63.2,
      "lmax": 67.8,
      "freq": 160,
      "event": "construction",
      "count": 13
    },
    {
      "site": "s4",
      "slot": 9,
      "laeq": 64.8,
      "lmax": 69.4,
      "freq": 630,
      "event": "voices",
      "count": 22
    },
    {
      "site": "s4",
      "slot": 10,
      "laeq": 61.4,
      "lmax": 65.8,
      "freq": 500,
      "event": "music",
      "count": 18
    },
    {
      "site": "s4",
      "slot": 11,
      "laeq": 54.6,
      "lmax": 58.8,
      "freq": 125,
      "event": "traffic",
      "count": 12
    },
    {
      "site": "s4",
      "slot": 12,
      "laeq": 50.8,
      "lmax": 54.6,
      "freq": 3150,
      "event": "insects",
      "count": 5
    },
    {
      "site": "s5",
      "slot": 1,
      "laeq": 50.2,
      "lmax": 53.2,
      "freq": 4000,
      "event": "insects",
      "count": 5
    },
    {
      "site": "s5",
      "slot": 2,
      "laeq": 48.6,
      "lmax": 51.4,
      "freq": 4000,
      "event": "insects",
      "count": 4
    },
    {
      "site": "s5",
      "slot": 3,
      "laeq": 49.4,
      "lmax": 53.8,
      "freq": 100,
      "event": "traffic",
      "count": 9
    },
    {
      "site": "s5",
      "slot": 4,
      "laeq": 68.4,
      "lmax": 74.2,
      "freq": 1000,
      "event": "voices",
      "count": 34
    },
    {
      "site": "s5",
      "slot": 5,
      "laeq": 71.6,
      "lmax": 77.6,
      "freq": 800,
      "event": "voices",
      "count": 42
    },
    {
      "site": "s5",
      "slot": 6,
      "laeq": 66.8,
      "lmax": 71.4,
      "freq": 630,
      "event": "voices",
      "count": 26
    },
    {
      "site": "s5",
      "slot": 7,
      "laeq": 63.4,
      "lmax": 67.8,
      "freq": 125,
      "event": "construction",
      "count": 14
    },
    {
      "site": "s5",
      "slot": 8,
      "laeq": 61.8,
      "lmax": 66.0,
      "freq": 800,
      "event": "voices",
      "count": 12
    },
    {
      "site": "s5",
      "slot": 9,
      "laeq": 59.6,
      "lmax": 63.8,
      "freq": 160,
      "event": "traffic",
      "count": 17
    },
    {
      "site": "s5",
      "slot": 10,
      "laeq": 58.4,
      "lmax": 62.6,
      "freq": 500,
      "event": "music",
      "count": 16
    },
    {
      "site": "s5",
      "slot": 11,
      "laeq": 53.2,
      "lmax": 57.0,
      "freq": 630,
      "event": "wind",
      "count": 6
    },
    {
      "site": "s5",
      "slot": 12,
      "laeq": 51.6,
      "lmax": 55.2,
      "freq": 3150,
      "event": "insects",
      "count": 4
    },
    {
      "site": "s6",
      "slot": 1,
      "laeq": 52.8,
      "lmax": 56.4,
      "freq": 160,
      "event": "water",
      "count": 8
    },
    {
      "site": "s6",
      "slot": 2,
      "laeq": 51.2,
      "lmax": 55.0,
      "freq": 200,
      "event": "water",
      "count": 7
    },
    {
      "site": "s6",
      "slot": 3,
      "laeq": 50.6,
      "lmax": 54.4,
      "freq": 125,
      "event": "water",
      "count": 8
    },
    {
      "site": "s6",
      "slot": 4,
      "laeq": 60.4,
      "lmax": 64.6,
      "freq": 3150,
      "event": "birds",
      "count": 12
    },
    {
      "site": "s6",
      "slot": 5,
      "laeq": 63.8,
      "lmax": 68.2,
      "freq": 800,
      "event": "voices",
      "count": 22
    },
    {
      "site": "s6",
      "slot": 6,
      "laeq": 64.6,
      "lmax": 69.4,
      "freq": 200,
      "event": "construction",
      "count": 11
    },
    {
      "site": "s6",
      "slot": 7,
      "laeq": 66.2,
      "lmax": 71.0,
      "freq": 630,
      "event": "voices",
      "count": 24
    },
    {
      "site": "s6",
      "slot": 8,
      "laeq": 67.4,
      "lmax": 72.2,
      "freq": 160,
      "event": "traffic",
      "count": 21
    },
    {
      "site": "s6",
      "slot": 9,
      "laeq": 69.8,
      "lmax": 74.6,
      "freq": 500,
      "event": "voices",
      "count": 31
    },
    {
      "site": "s6",
      "slot": 10,
      "laeq": 68.6,
      "lmax": 73.0,
      "freq": 400,
      "event": "music",
      "count": 24
    },
    {
      "site": "s6",
      "slot": 11,
      "laeq": 56.4,
      "lmax": 60.2,
      "freq": 250,
      "event": "water",
      "count": 9
    },
    {
      "site": "s6",
      "slot": 12,
      "laeq": 55.8,
      "lmax": 59.4,
      "freq": 160,
      "event": "water",
      "count": 6
    },
    {
      "site": "s7",
      "slot": 1,
      "laeq": 57.4,
      "lmax": 61.2,
      "freq": 200,
      "event": "water",
      "count": 9
    },
    {
      "site": "s7",
      "slot": 2,
      "laeq": 56.2,
      "lmax": 60.0,
      "freq": 160,
      "event": "water",
      "count": 8
    },
    {
      "site": "s7",
      "slot": 3,
      "laeq": 55.0,
      "lmax": 58.6,
      "freq": 125,
      "event": "water",
      "count": 6
    },
    {
      "site": "s7",
      "slot": 4,
      "laeq": 61.8,
      "lmax": 65.6,
      "freq": 1000,
      "event": "voices",
      "count": 16
    },
    {
      "site": "s7",
      "slot": 5,
      "laeq": 62.6,
      "lmax": 66.4,
      "freq": 100,
      "event": "traffic",
      "count": 19
    },
    {
      "site": "s7",
      "slot": 6,
      "laeq": 63.4,
      "lmax": 67.8,
      "freq": 125,
      "event": "construction",
      "count": 12
    },
    {
      "site": "s7",
      "slot": 7,
      "laeq": 65.0,
      "lmax": 69.6,
      "freq": 500,
      "event": "music",
      "count": 14
    },
    {
      "site": "s7",
      "slot": 8,
      "laeq": 66.6,
      "lmax": 70.8,
      "freq": 630,
      "event": "music",
      "count": 18
    },
    {
      "site": "s7",
      "slot": 9,
      "laeq": 70.4,
      "lmax": 75.2,
      "freq": 800,
      "event": "voices",
      "count": 30
    },
    {
      "site": "s7",
      "slot": 10,
      "laeq": 72.6,
      "lmax": 77.4,
      "freq": 400,
      "event": "music",
      "count": 27
    },
    {
      "site": "s7",
      "slot": 11,
      "laeq": 60.8,
      "lmax": 64.6,
      "freq": 1250,
      "event": "wind",
      "count": 7
    },
    {
      "site": "s7",
      "slot": 12,
      "laeq": 58.4,
      "lmax": 62.2,
      "freq": 160,
      "event": "water",
      "count": 7
    },
    {
      "site": "s8",
      "slot": 1,
      "laeq": 60.4,
      "lmax": 64.8,
      "freq": 80,
      "event": "traffic",
      "count": 24
    },
    {
      "site": "s8",
      "slot": 2,
      "laeq": 58.8,
      "lmax": 63.2,
      "freq": 63,
      "event": "traffic",
      "count": 19
    },
    {
      "site": "s8",
      "slot": 3,
      "laeq": 57.6,
      "lmax": 62.4,
      "freq": 80,
      "event": "traffic",
      "count": 17
    },
    {
      "site": "s8",
      "slot": 4,
      "laeq": 69.8,
      "lmax": 74.6,
      "freq": 100,
      "event": "traffic",
      "count": 46
    },
    {
      "site": "s8",
      "slot": 5,
      "laeq": 72.6,
      "lmax": 78.0,
      "freq": 80,
      "event": "traffic",
      "count": 58
    },
    {
      "site": "s8",
      "slot": 6,
      "laeq": 74.2,
      "lmax": 88.7,
      "freq": 200,
      "event": "construction",
      "count": 11
    },
    {
      "site": "s8",
      "slot": 7,
      "laeq": 75.4,
      "lmax": 80.2,
      "freq": 100,
      "event": "traffic",
      "count": 52
    },
    {
      "site": "s8",
      "slot": 8,
      "laeq": 72.4,
      "lmax": 91.9,
      "freq": 160,
      "event": "construction",
      "count": 13
    },
    {
      "site": "s8",
      "slot": 9,
      "laeq": 71.2,
      "lmax": 87.4,
      "freq": 160,
      "event": "construction",
      "count": 12
    },
    {
      "site": "s8",
      "slot": 10,
      "laeq": 76.8,
      "lmax": 84.2,
      "freq": 80,
      "event": "traffic",
      "count": 64
    },
    {
      "site": "s8",
      "slot": 11,
      "laeq": 66.4,
      "lmax": 71.8,
      "freq": 100,
      "event": "traffic",
      "count": 38
    },
    {
      "site": "s8",
      "slot": 12,
      "laeq": 62.8,
      "lmax": 67.6,
      "freq": 80,
      "event": "traffic",
      "count": 27
    }
  ]
};
