"""Generate a standalone offline HTML sprite & animation review studio directly from sprites.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_SRC = ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from xiaobai import sprites  # noqa: E402

ACTION_GROUPS: list[dict] = [
    {"id": "idle", "title": "待机 · 呼吸", "frames": ["idle_1", "idle_2", "idle_3"], "fps": 2.4},
    {"id": "idle_tilt", "title": "待机 · 歪头杀", "frames": ["idle_tilt_1", "idle_tilt_2"], "fps": 1.4},
    {"id": "idle_look", "title": "待机 · 左右张望", "frames": ["idle_look_1", "idle_look_2"], "fps": 1.6},
    {"id": "blink", "title": "眨眼", "frames": ["idle_1", "idle_1", "blink"], "fps": 2.2},
    {"id": "walk", "title": "行走（纯侧面4腿）", "frames": ["walk_1", "walk_2", "walk_3", "walk_4"], "fps": 6.5},
    {"id": "run", "title": "奔跑（纯侧面）", "frames": ["run_1", "run_2", "run_3", "run_4"], "fps": 8.5},
    {"id": "sit", "title": "端坐", "frames": ["sit_1", "sit_2"], "fps": 1.8},
    {"id": "loaf", "title": "猫猫面包（配软垫）", "frames": ["loaf_1", "loaf_2"], "fps": 1.2, "under": "prop_cushion"},
    {"id": "sleep", "title": "睡觉（配软垫）", "frames": ["sleep_1", "sleep_2"], "fps": 1.2, "under": "prop_cushion"},
    {"id": "sleep_night", "title": "深夜睡帽午睡", "frames": ["sleep_1", "sleep_2"], "fps": 1.2, "under": "prop_cushion", "forceAcc": "sleep_cap"},
    {"id": "sleep_bare", "title": "睡觉（无垫子）", "frames": ["sleep_1", "sleep_2"], "fps": 1.2},
    {"id": "groom", "title": "舔毛洗脸", "frames": ["groom_1", "groom_2", "groom_3"], "fps": 4.5},
    {"id": "stretch", "title": "伸懒腰", "frames": ["stretch_1", "stretch_2", "stretch_2", "stretch_1"], "fps": 1.8},
    {"id": "yawn", "title": "打哈欠", "frames": ["yawn_1", "yawn_2", "yawn_2", "yawn_1"], "fps": 2.2},
    {"id": "type", "title": "打字 · 交替拍爪", "frames": ["type_1", "type_2"], "fps": 5.0, "over": "prop_keyboard"},
    {"id": "type_slam", "title": "打字 · 兴奋双爪", "frames": ["type_slam_1", "type_slam_2"], "fps": 6.0, "over": "prop_keyboard"},
    {"id": "type_think", "title": "打字 · 托腮思考", "frames": ["type_think"], "fps": 1.5, "over": "prop_keyboard"},
    {"id": "read", "title": "举书阅读 & 翻页", "frames": ["read_1", "read_2", "read_1", "read_3"], "fps": 1.6},
    {"id": "sketch", "title": "写手账涂鸦", "frames": ["sketch_1", "sketch_2"], "fps": 3.2, "over": "prop_sketchpad"},
    {"id": "tea", "title": "喝热茶发呆", "frames": ["sit_1", "sit_2", "blink"], "fps": 1.4, "side": "prop_teacup"},
    {"id": "knead", "title": "垫子上踩奶", "frames": ["knead_1", "knead_2"], "fps": 2.6, "under": "prop_cushion"},
    {"id": "catnip", "title": "嗅嗅小猫草", "frames": ["catnip_1", "catnip_2"], "fps": 2.0, "side": "prop_catnip"},
    {"id": "fishbowl", "title": "鱼缸捞小鱼", "frames": ["fishbowl_1", "fishbowl_2"], "fps": 1.8, "sideFrames": ["prop_fishbowl_1", "prop_fishbowl_2"]},
    {"id": "tail_chase", "title": "扑尾巴转圈 (360°)", "frames": ["tail_chase_1", "tail_chase_2", "tail_chase_3", "tail_chase_4"], "fps": 7.5, "spinOrbit": True},
    {"id": "high_five", "title": "伸爪求击掌", "frames": ["high_five_1", "high_five_2"], "fps": 2.2},
    {"id": "rain_shelter", "title": "小乌云避雨", "frames": ["shelter_1", "shelter_2"], "fps": 2.0, "overTop": "rain_cloud"},
    {"id": "box", "title": "纸箱躲猫猫", "frames": ["box_1", "box_2", "box_1", "box_3"], "fps": 1.4},
    {"id": "pounce", "title": "蓄力扑跃", "frames": ["pounce_prep_1", "pounce_prep_2", "jump_up", "fall_down"], "fps": 4.0},
    {"id": "grab", "title": "被拎起来扑腾", "frames": ["grab_1", "grab_2"], "fps": 8.0},
    {"id": "parachute", "title": "乘降落伞飘落", "frames": ["happy_1", "grab_1"], "fps": 2.4, "parachute": True},
    {"id": "eat", "title": "吃东西", "frames": ["eat_1", "eat_2"], "fps": 5.0},
    {"id": "happy", "title": "开心蹦跶", "frames": ["happy_1", "happy_2"], "fps": 5.0},
    {"id": "chin", "title": "挠下巴享受", "frames": ["chin_1", "chin_2"], "fps": 2.4},
    {"id": "dance", "title": "听歌摇摆", "frames": ["dance_1", "dance_2"], "fps": 3.4},
    {"id": "dizzy", "title": "晕眩转圈", "frames": ["dizzy_1", "dizzy_2"], "fps": 6.0},
    {"id": "watch", "title": "好奇盯鼠标", "frames": ["watch_1", "watch_2"], "fps": 3.5},
    {"id": "star_eyes", "title": "星星眼", "frames": ["star_eyes"], "fps": 1.5},
    {"id": "perch_cloud", "title": "悬空停靠 · 小云朵", "frames": ["perch_1", "perch_2"], "fps": 1.5, "pin": "cloud"},
    {"id": "perch_shelf", "title": "悬空停靠 · 木隔板", "frames": ["perch_1", "perch_2"], "fps": 1.5, "pin": "shelf"},
    {"id": "perch_moon", "title": "悬空停靠 · 小月亮", "frames": ["perch_1", "perch_2"], "fps": 1.5, "pin": "moon"},
    {"id": "perch_balloon", "title": "悬空停靠 · 小气球", "frames": ["perch_1", "perch_2"], "fps": 1.5, "pin": "balloon"},
]

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>小白像素动作审核工坊 (Review Studio)</title>
<style>
  :root {
    --bg: #181c24;
    --panel: #222733;
    --card: #282f3e;
    --border: rgba(255, 255, 255, 0.11);
    --text: #f3f0ea;
    --muted: #a4adc0;
    --accent: #f6a656;
    --accent-dark: #2a1c17;
    --stage-bg: #2e3646;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: "Microsoft YaHei UI", "PingFang SC", system-ui, sans-serif;
    background: var(--bg);
    color: var(--text);
    padding-bottom: 84px;
  }
  header {
    position: sticky;
    top: 0;
    z-index: 20;
    background: rgba(24, 28, 36, 0.94);
    backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--border);
    padding: 12px 18px;
  }
  .title-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 10px;
  }
  h1 {
    font-size: 18px;
    margin: 0;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .badge {
    font-size: 11px;
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(246, 166, 86, 0.18);
    color: var(--accent);
    border: 1px solid rgba(246, 166, 86, 0.35);
  }
  .controls {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 14px;
    align-items: center;
    font-size: 12px;
  }
  .group {
    display: flex;
    align-items: center;
    gap: 4px;
    flex-wrap: wrap;
  }
  .group-label {
    color: var(--muted);
    margin-right: 2px;
  }
  button {
    border: 1px solid var(--border);
    background: var(--panel);
    color: var(--text);
    padding: 5px 10px;
    border-radius: 7px;
    font-size: 12px;
    cursor: pointer;
    transition: background 0.15s, border-color 0.15s, transform 0.1s;
    font-family: inherit;
  }
  button:hover { background: #31394a; }
  button.active {
    background: var(--accent);
    color: var(--accent-dark);
    border-color: var(--accent);
    font-weight: 700;
  }
  button.primary {
    background: #4fa8f5;
    color: #0e1c2b;
    border-color: #4fa8f5;
    font-weight: 700;
  }
  button.primary:hover { background: #6ebaff; }
  .overall-box {
    max-width: 1480px;
    margin: 14px auto 0;
    padding: 0 18px;
  }
  .overall-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 12px 14px;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
  }
  @media (max-width: 820px) {
    .overall-card { grid-template-columns: 1fr; }
  }
  .overall-field label {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 12px;
    font-weight: 700;
    margin-bottom: 6px;
  }
  .swatch-row {
    display: inline-flex;
    gap: 3px;
    margin-left: 4px;
  }
  .swatch {
    width: 12px;
    height: 12px;
    border-radius: 3px;
    border: 1px solid rgba(255,255,255,0.28);
  }
  .overall-textarea {
    width: 100%;
    min-height: 44px;
    resize: vertical;
    border: 1px solid var(--border);
    background: rgba(18, 22, 30, 0.72);
    color: var(--text);
    border-radius: 7px;
    padding: 7px 9px;
    font-size: 12px;
    font-family: inherit;
    outline: none;
  }
  .overall-textarea:focus { border-color: var(--accent); }
  main {
    max-width: 1480px;
    margin: 0 auto;
    padding: 18px;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
    gap: 14px;
  }
  .grid.single-frames {
    grid-template-columns: repeat(auto-fill, minmax(176px, 1fr));
  }
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 10px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .card.has-note {
    border-color: rgba(246, 166, 86, 0.72);
    box-shadow: 0 0 0 1px rgba(246, 166, 86, 0.25);
  }
  .card-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
  }
  .card-title {
    font-size: 13px;
    font-weight: 700;
  }
  .frame-tag {
    font-family: ui-monospace, Consolas, monospace;
    font-size: 11px;
    color: #9ed0ff;
    background: rgba(79, 168, 245, 0.14);
    border: 1px solid rgba(79, 168, 245, 0.28);
    padding: 2px 6px;
    border-radius: 5px;
    cursor: pointer;
  }
  .frame-tag:hover { background: rgba(79, 168, 245, 0.28); }
  .stage {
    border-radius: 9px;
    display: flex;
    align-items: center;
    justify-content: center;
    min-height: 150px;
    background: var(--stage-bg);
    overflow: hidden;
    position: relative;
  }
  .stage.light { background: #ebeef3; }
  .stage.checker {
    background-color: #2f3542;
    background-image:
      linear-gradient(45deg, #3c4352 25%, transparent 25%),
      linear-gradient(-45deg, #3c4352 25%, transparent 25%),
      linear-gradient(45deg, transparent 75%, #3c4352 75%),
      linear-gradient(-45deg, transparent 75%, #3c4352 75%);
    background-size: 16px 16px;
    background-position: 0 0, 0 8px, 8px -8px, -8px 0;
  }
  canvas {
    image-rendering: pixelated;
    image-rendering: crisp-edges;
  }
  .note-input {
    width: 100%;
    border: 1px solid var(--border);
    background: rgba(18, 22, 30, 0.72);
    color: var(--text);
    border-radius: 7px;
    padding: 6px 8px;
    font-size: 12px;
    font-family: inherit;
    outline: none;
  }
  .note-input:focus { border-color: var(--accent); }
  .card-meta {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 11px;
    color: var(--muted);
  }
  .footer-bar {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    background: rgba(24, 28, 36, 0.96);
    border-top: 1px solid var(--border);
    padding: 10px 18px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    font-size: 12px;
    color: var(--muted);
  }
  .toast {
    position: fixed;
    right: 20px;
    bottom: 64px;
    background: #2ecc71;
    color: #0e2417;
    font-weight: 700;
    padding: 8px 14px;
    border-radius: 8px;
    font-size: 12px;
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.2s;
  }
  .toast.show { opacity: 1; }
</style>
</head>
<body>
<header>
  <div class="title-row">
    <h1>🐱 小白像素动作审核工坊 <span class="badge" id="stats-badge"></span></h1>
    <div class="group">
      <button id="tab-actions" class="active">🎬 动作动画预览</button>
      <button id="tab-frames">🧩 全部单帧逐帧图鉴</button>
    </div>
  </div>
  <div class="controls">
    <div class="group" id="skin-group"><span class="group-label">皮肤:</span></div>
    <div class="group" id="acc-group"><span class="group-label">配饰:</span></div>
    <div class="group" id="scale-group"><span class="group-label">放大:</span></div>
    <div class="group" id="bg-group"><span class="group-label">背景:</span></div>
    <div class="group">
      <button id="btn-mirror">↔️ 镜像: 右</button>
      <button id="btn-play" class="active">⏸ 暂停</button>
      <button id="btn-prev">⏮ 上一帧</button>
      <button id="btn-next">⏭ 下一帧</button>
      <button id="btn-speed">速度: 1x</button>
    </div>
  </div>
</header>

<section class="overall-box">
  <div class="overall-card">
    <div class="overall-field">
      <label id="skin-note-label">🎨 当前皮肤意见</label>
      <textarea id="skin-note-input" class="overall-textarea" placeholder="写当前选中皮肤的整体配色、花纹、轮廓意见…"></textarea>
    </div>
    <div class="overall-field">
      <label>✨ 全局整体意见 / 新互动想法</label>
      <textarea id="global-note-input" class="overall-textarea" placeholder="写整体节奏、比例、尾巴长度或想加的新互动点子…"></textarea>
    </div>
  </div>
</section>

<main>
  <div id="grid" class="grid"></div>
</main>

<div class="footer-bar">
  <span id="note-summary">提示：点蓝色帧名可复制名称；在任意卡片下方写修改意见，再一键复制粘贴给助手。</span>
  <div class="group">
    <button id="btn-clear-notes">清空意见</button>
    <button id="btn-copy-notes" class="primary">📋 复制全部审核意见</button>
  </div>
</div>
<div class="toast" id="toast">已复制！</div>

<script>
const DATA = __SPRITE_DATA__;

const state = {
  tab: "actions",
  skin: "ragdoll",
  acc: "none",
  scale: 4,
  bg: "dark",
  mirror: false,
  playing: true,
  speed: 1.0,
  manualStep: 0,
  notes: {},
  skinNotes: {},
  globalNote: "",
};

const speeds = [0.5, 1.0, 1.5];
const STORAGE_KEY = "xiaobai_review_notes_v8";
try {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved) {
    const parsed = JSON.parse(saved);
    if (parsed.notes) {
      state.notes = parsed.notes || {};
      state.skinNotes = parsed.skinNotes || {};
      state.globalNote = parsed.globalNote || "";
    } else {
      state.notes = parsed;
    }
  }
} catch {}

function saveNotes() {
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ notes: state.notes, skinNotes: state.skinNotes, globalNote: state.globalNote })
    );
  } catch {}
  updateNoteSummary();
}

function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(showToast._tm);
  showToast._tm = setTimeout(() => t.classList.remove("show"), 1600);
}

function copyText(txt, okMsg = "已复制！") {
  navigator.clipboard?.writeText(txt).then(() => showToast(okMsg)).catch(() => {
    const ta = document.createElement("textarea");
    ta.value = txt;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
    showToast(okMsg);
  });
}

const gridCanvasCache = new Map();

function getGridCanvas(cacheKey, rows, palette, mirror) {
  let off = gridCanvasCache.get(cacheKey);
  if (off) return off;
  const h = rows.length;
  const w = rows[0].length;
  off = document.createElement("canvas");
  off.width = w;
  off.height = h;
  const octx = off.getContext("2d");
  octx.imageSmoothingEnabled = false;
  for (let y = 0; y < h; y++) {
    const row = rows[y];
    for (let x = 0; x < w; x++) {
      const ch = row[x];
      if (ch === ".") continue;
      const col = palette[ch];
      if (!col) continue;
      octx.fillStyle = col;
      const dx = mirror ? (w - 1 - x) : x;
      octx.fillRect(dx, y, 1, 1);
    }
  }
  gridCanvasCache.set(cacheKey, off);
  return off;
}

function drawGrid(ctx, rows, palette, ox, oy, scale, mirror, cacheKey) {
  const h = rows.length;
  const w = rows[0].length;
  const key = cacheKey || `${w}x${h}:${rows.join("")}:${JSON.stringify(palette)}:${mirror ? 1 : 0}`;
  const off = getGridCanvas(key, rows, palette, mirror);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(off, Math.round(ox), Math.round(oy), Math.round(w * scale), Math.round(h * scale));
}

function getAccAnchor(frameName, accName, mirror) {
  const [rawCx, topY] = DATA.head_anchors[frameName] || [12, 6];
  const cx = mirror ? (23 - rawCx) : rawCx;
  const rows = DATA.props[accName];
  if (!rows) return [cx, topY];
  const w = rows[0].length;
  const h = rows.length;
  const offsets = {
    santa_hat: [mirror ? -1 : 1, -h + 3],
    sleep_cap: [mirror ? -1 : 1, -h + 3],
    crown: [0, -h + 2],
    bow: [mirror ? -3 : 3, -h + 2],
    sprout: [0, -h + 2],
  };
  const [ox, oy] = offsets[accName] || [0, -h + 2];
  return [cx - Math.floor(w / 2) + ox, topY + oy];
}

function renderComposite(canvas, frameName, opts = {}, elapsedSec = 0) {
  const s = state.scale;
  const cw = Math.max(180, 44 * s);
  const ch = Math.max(150, 42 * s);
  if (canvas.width !== cw || canvas.height !== ch) {
    canvas.width = cw;
    canvas.height = ch;
  }
  const ctx = canvas.getContext("2d");
  ctx.imageSmoothingEnabled = false;
  ctx.clearRect(0, 0, cw, ch);

  const spritePx = 24 * s;
  const sx = Math.round((cw - spritePx) / 2);
  const sy = Math.round(ch - spritePx - 6 * s);
  const mirror = opts.spinOrbit
    ? false
    : (opts.scamper
      ? (Math.sin(elapsedSec * 4.4) < 0 ? !state.mirror : state.mirror)
      : state.mirror);
  const scamperDx = opts.spinOrbit
    ? Math.round(Math.sin(elapsedSec * 5.2) * (s * 4.2))
    : (opts.scamper ? Math.round(Math.sin(elapsedSec * 4.4) * (s * 8.5)) : 0);
  const scamperDy = opts.spinOrbit
    ? -Math.round(Math.abs(Math.sin(elapsedSec * 10.4)) * (s * 0.8))
    : (opts.scamper ? -Math.round(Math.abs(Math.sin(elapsedSec * 8.8)) * (s * 1.4)) : 0);
  const floatDy = (opts.pin === "cloud" || opts.pin === "moon" || opts.pin === "balloon")
    ? Math.round(Math.sin(elapsedSec * 2.2) * (s * 0.8))
    : 0;
  const swayAngle = opts.parachute ? Math.sin(elapsedSec * 2.6) * 0.16 : 0;

  ctx.save();
  if (floatDy !== 0 || scamperDx !== 0 || scamperDy !== 0) ctx.translate(scamperDx, floatDy + scamperDy);
  if (swayAngle !== 0) {
    const px = Math.round(sx + spritePx / 2);
    const py = Math.round(sy - 6 * s);
    ctx.translate(px, py);
    ctx.rotate(swayAngle);
    ctx.translate(-px, -py);
  }

  // Under props
  if (opts.under) {
    const pr = DATA.props[opts.under];
    const pw = pr[0].length * s;
    const ph = pr.length * s;
    drawGrid(ctx, pr, DATA.prop_palettes[opts.under], sx + Math.floor((spritePx - pw) / 2), sy + spritePx - ph + s, s, false);
  }
  if (opts.pin === "cloud") {
    const pr = DATA.props.pin_cloud;
    drawGrid(ctx, pr, DATA.prop_palettes.pin_cloud, sx, sy + spritePx - 4 * s, s, false);
  } else if (opts.pin === "shelf") {
    const pr = DATA.props.pin_shelf;
    drawGrid(ctx, pr, DATA.prop_palettes.pin_shelf, sx, sy + spritePx - 3 * s, s, false);
  } else if (opts.pin === "moon") {
    const pr = DATA.props.pin_moon;
    drawGrid(ctx, pr, DATA.prop_palettes.pin_moon, sx, sy + spritePx - 10 * s, s, false);
  } else if (opts.pin === "balloon") {
    const pr = DATA.props.pin_balloon;
    const bw = pr[0].length * s;
    const bh = pr.length * s;
    const bx = sx + Math.floor((spritePx - bw) / 2);
    const by = sy - bh + 3 * s;
    ctx.strokeStyle = "#fff5e6";
    ctx.lineWidth = Math.max(1.5, s * 0.4);
    ctx.beginPath();
    ctx.moveTo(sx + spritePx / 2, by + bh - 2);
    ctx.lineTo(sx + spritePx / 2, sy + 11 * s);
    ctx.stroke();
    drawGrid(ctx, pr, DATA.prop_palettes.pin_balloon, bx, by, s, false);
  }

  // Parachute behind/above
  if (opts.parachute) {
    const pr = DATA.props.parachute;
    const pw = pr[0].length * s;
    const ph = pr.length * s;
    const px = sx + Math.floor((spritePx - pw) / 2);
    const py = sy - ph - s;
    ctx.strokeStyle = "#fff5e6";
    ctx.lineWidth = Math.max(1.4, s * 0.35);
    ctx.beginPath();
    ctx.moveTo(px + 2 * s, py + ph - 2 * s);
    ctx.lineTo(sx + 7 * s, sy + 12 * s);
    ctx.moveTo(px + pw - 2 * s, py + ph - 2 * s);
    ctx.lineTo(sx + spritePx - 7 * s, sy + 12 * s);
    ctx.stroke();
    drawGrid(ctx, pr, DATA.prop_palettes.parachute, px, py, s, false);
  }

  // Cat frame
  const petRows = DATA.pet_frames[frameName];
  if (petRows) {
    drawGrid(
      ctx,
      petRows,
      DATA.skins[state.skin].palette,
      sx,
      sy,
      s,
      mirror,
      `pet:${state.skin}:${frameName}:${mirror ? 1 : 0}`
    );
  }

  // Accessory (or forced preview accessory like sleep_cap)
  const accName = (state.acc === "none" && opts.forceAcc) ? opts.forceAcc : state.acc;
  if (accName !== "none") {
    const [ax, ay] = getAccAnchor(frameName, accName, mirror);
    drawGrid(
      ctx,
      DATA.props[accName],
      DATA.prop_palettes[accName],
      sx + ax * s,
      sy + ay * s,
      s,
      mirror,
      `prop:${accName}:${mirror ? 1 : 0}`
    );
  }

  // Foreground / side props
  const ps = Math.max(2, s - 1);
  if (opts.over) {
    const pr = DATA.props[opts.over];
    const pw = pr[0].length * ps;
    const ph = pr.length * ps;
    drawGrid(ctx, pr, DATA.prop_palettes[opts.over], sx + Math.floor((spritePx - pw) / 2), sy + spritePx - ph + s, ps, false);
  }
  const sideProp = (opts.sideFrames && opts.sideFrames.length)
    ? opts.sideFrames[Math.floor(elapsedSec * 1.3) % opts.sideFrames.length]
    : opts.side;
  if (sideProp) {
    const pr = DATA.props[sideProp];
    const pw = pr[0].length * ps;
    const ph = pr.length * ps;
    const cupX = mirror ? (sx - pw + 2 * s) : (sx + spritePx - 2 * s);
    const cupY = sy + spritePx - ph;
    drawGrid(ctx, pr, DATA.prop_palettes[sideProp], cupX, cupY, ps, false, `prop:${sideProp}:0`);
    // Live rising steam wisps above teacup!
    if (sideProp === "prop_teacup") {
      for (let i = 0; i < 3; i++) {
        const phase = (elapsedSec * 0.9 + i * 0.33) % 1.0;
        const stx = cupX + pw / 2 + (i - 1) * (ps * 2.2) + Math.sin(phase * Math.PI * 2 + i) * ps;
        const sty = cupY - ps - phase * (s * 8.5);
        const r = Math.max(2, (ps * 0.85) + phase * ps * 0.8);
        ctx.fillStyle = `rgba(255, 255, 255, ${((1 - phase) * 0.72).toFixed(2)})`;
        ctx.beginPath();
        ctx.ellipse(stx, sty, r, r * 0.78, 0, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }
  // Optional floating prop directly above the cat (e.g. rain_cloud)
  if (opts.overTop) {
    const pr = DATA.props[opts.overTop];
    const pw = pr[0].length * ps;
    const ph = pr.length * ps;
    const ox = sx + Math.floor((spritePx - pw) / 2);
    const oy = sy - ph + s * 3 + Math.round(Math.sin(elapsedSec * 2.4) * ps * 0.8);
    drawGrid(ctx, pr, DATA.prop_palettes[opts.overTop], ox, oy, ps, false, `prop:${opts.overTop}:0`);
    if (opts.overTop === "rain_cloud") {
      ctx.fillStyle = "#80cfff";
      for (let i = 0; i < 4; i++) {
        const phase = (elapsedSec * 1.9 + i * 0.25) % 1.0;
        const dx = ox + ps * 2 + i * ((pw - ps * 4) / 3);
        const dy = oy + ph - ps + phase * (s * 6.5);
        ctx.fillRect(Math.round(dx), Math.round(dy), Math.max(2, Math.floor(ps * 0.6)), Math.max(4, ps * 2));
      }
    }
  }
  ctx.restore();
}

let cardEntries = [];

function buildGrid() {
  const grid = document.getElementById("grid");
  grid.innerHTML = "";
  grid.className = state.tab === "frames" ? "grid single-frames" : "grid";
  cardEntries = [];

  const stageClass = state.bg === "light" ? "stage light" : (state.bg === "checker" ? "stage checker" : "stage");

  const items = state.tab === "actions"
    ? DATA.actions
    : Object.keys(DATA.pet_frames).map(fn => ({ id: "frame:" + fn, title: fn, frames: [fn], fps: 1 }));

  for (const item of items) {
    const noteKey = item.id;
    const card = document.createElement("div");
    card.className = "card" + ((state.notes[noteKey] || "").trim() ? " has-note" : "");

    const head = document.createElement("div");
    head.className = "card-head";
    const title = document.createElement("div");
    title.className = "card-title";
    title.textContent = item.title;
    const tag = document.createElement("span");
    tag.className = "frame-tag";
    tag.title = "点击复制帧名";
    tag.textContent = item.frames[0];
    tag.onclick = () => copyText(tag.textContent, `已复制帧名: ${tag.textContent}`);
    head.append(title, tag);

    const stage = document.createElement("div");
    stage.className = stageClass;
    const canvas = document.createElement("canvas");
    stage.appendChild(canvas);

    const meta = document.createElement("div");
    meta.className = "card-meta";
    meta.innerHTML = `<span>${item.frames.length} 帧</span><span class="cur-idx">1/${item.frames.length}</span>`;

    const input = document.createElement("input");
    input.className = "note-input";
    input.placeholder = "写修改意见…";
    input.value = state.notes[noteKey] || "";
    input.oninput = () => {
      state.notes[noteKey] = input.value;
      card.classList.toggle("has-note", Boolean(input.value.trim()));
      saveNotes();
    };

    card.append(head, stage, meta, input);
    grid.appendChild(card);
    cardEntries.push({ item, canvas, tag, idxSpan: meta.querySelector(".cur-idx") });
  }
  drawAll(0);
}

function drawAll(elapsedSec) {
  for (const entry of cardEntries) {
    const frames = entry.item.frames;
    const idx = state.playing
      ? Math.floor(elapsedSec * (entry.item.fps || 2) * state.speed) % frames.length
      : ((state.manualStep % frames.length) + frames.length) % frames.length;
    const fn = frames[idx];
    renderComposite(entry.canvas, fn, entry.item, elapsedSec);
    if (entry.tag.textContent !== fn) entry.tag.textContent = fn;
    entry.idxSpan.textContent = `${idx + 1}/${frames.length}`;
  }
}

function updateNoteSummary() {
  const actCount = Object.values(state.notes).filter(v => v && v.trim()).length;
  const skinCount = Object.values(state.skinNotes).filter(v => v && v.trim()).length;
  const gCount = (state.globalNote || "").trim() ? 1 : 0;
  const total = actCount + skinCount + gCount;
  document.getElementById("note-summary").textContent =
    total > 0
      ? `已填写 ${total} 条审核意见（含皮肤/整体 ${skinCount + gCount} 条），点击右侧按钮复制清单。`
      : "提示：点蓝色帧名可复制名称；支持填写皮肤意见、整体意见和单帧/动作意见。";
}

function syncSkinNotePanel() {
  const info = DATA.skins[state.skin];
  const label = document.getElementById("skin-note-label");
  const swKeys = ["o", "l", "b", "s", "t", "e", "c"];
  const swatches = swKeys
    .filter(k => info.palette[k])
    .map(k => `<span class="swatch" style="background:${info.palette[k]}" title="${k}: ${info.palette[k]}"></span>`)
    .join("");
  label.innerHTML = `🎨 小白外观配色意见：${info.label} <span class="swatch-row">${swatches}</span>`;
  document.getElementById("skin-note-input").value = state.skinNotes[state.skin] || "";
}

function buildButtonGroup(containerId, entries, currentKey, onPick) {
  const box = document.getElementById(containerId);
  for (const [key, label] of entries) {
    const btn = document.createElement("button");
    btn.textContent = label;
    btn.dataset.key = key;
    if (key === currentKey) btn.classList.add("active");
    btn.onclick = () => {
      for (const b of box.querySelectorAll("button")) b.classList.remove("active");
      btn.classList.add("active");
      onPick(key);
    };
    box.appendChild(btn);
  }
}

function initUI() {
  const skinKeys = Object.keys(DATA.skins);
  document.getElementById("stats-badge").textContent =
    `${Object.keys(DATA.pet_frames).length} 帧 · ${DATA.actions.length} 组动作`;

  const skinGroupEl = document.getElementById("skin-group");
  if (skinKeys.length <= 1) {
    skinGroupEl.style.display = "none";
  } else {
    buildButtonGroup(
      "skin-group",
      Object.entries(DATA.skins).map(([k, v]) => [k, v.label]),
      state.skin,
      (k) => { state.skin = k; syncSkinNotePanel(); drawAll(lastElapsed); }
    );
  }
  const skinNoteInput = document.getElementById("skin-note-input");
  skinNoteInput.oninput = () => {
    state.skinNotes[state.skin] = skinNoteInput.value;
    saveNotes();
  };
  const globalNoteInput = document.getElementById("global-note-input");
  globalNoteInput.value = state.globalNote || "";
  globalNoteInput.oninput = () => {
    state.globalNote = globalNoteInput.value;
    saveNotes();
  };
  syncSkinNotePanel();
  buildButtonGroup(
    "acc-group",
    Object.entries(DATA.accessories),
    state.acc,
    (k) => { state.acc = k; drawAll(lastElapsed); }
  );
  buildButtonGroup(
    "scale-group",
    [[3, "3x"], [4, "4x"], [6, "6x"], [8, "8x"]],
    state.scale,
    (k) => { state.scale = Number(k); drawAll(lastElapsed); }
  );
  buildButtonGroup(
    "bg-group",
    [["dark", "深色"], ["light", "浅色"], ["checker", "棋盘格"]],
    state.bg,
    (k) => {
      state.bg = k;
      const cls = k === "light" ? "stage light" : (k === "checker" ? "stage checker" : "stage");
      document.querySelectorAll(".stage").forEach(el => el.className = cls);
    }
  );

  const tabA = document.getElementById("tab-actions");
  const tabF = document.getElementById("tab-frames");
  tabA.onclick = () => {
    state.tab = "actions";
    tabA.classList.add("active");
    tabF.classList.remove("active");
    buildGrid();
  };
  tabF.onclick = () => {
    state.tab = "frames";
    tabF.classList.add("active");
    tabA.classList.remove("active");
    buildGrid();
  };

  document.getElementById("btn-mirror").onclick = (e) => {
    state.mirror = !state.mirror;
    e.target.textContent = state.mirror ? "↔️ 镜像: 左" : "↔️ 镜像: 右";
    drawAll(lastElapsed);
  };
  document.getElementById("btn-play").onclick = (e) => {
    state.playing = !state.playing;
    e.target.textContent = state.playing ? "⏸ 暂停" : "▶ 播放";
    e.target.classList.toggle("active", state.playing);
    drawAll(lastElapsed);
  };
  document.getElementById("btn-prev").onclick = () => {
    state.playing = false;
    state.manualStep -= 1;
    const bp = document.getElementById("btn-play");
    bp.textContent = "▶ 播放";
    bp.classList.remove("active");
    drawAll(lastElapsed);
  };
  document.getElementById("btn-next").onclick = () => {
    state.playing = false;
    state.manualStep += 1;
    const bp = document.getElementById("btn-play");
    bp.textContent = "▶ 播放";
    bp.classList.remove("active");
    drawAll(lastElapsed);
  };
  document.getElementById("btn-speed").onclick = (e) => {
    const idx = (speeds.indexOf(state.speed) + 1) % speeds.length;
    state.speed = speeds[idx];
    e.target.textContent = `速度: ${state.speed}x`;
  };
  document.getElementById("btn-clear-notes").onclick = () => {
    state.notes = {};
    state.skinNotes = {};
    state.globalNote = "";
    document.getElementById("global-note-input").value = "";
    syncSkinNotePanel();
    saveNotes();
    buildGrid();
  };
  document.getElementById("btn-copy-notes").onclick = () => {
    const lines = [];
    if ((state.globalNote || "").trim()) {
      lines.push(`- **整体美术/互动意见**: ${state.globalNote.trim()}`);
    }
    for (const [sk, info] of Object.entries(DATA.skins)) {
      const sn = (state.skinNotes[sk] || "").trim();
      if (sn) lines.push(`- **皮肤 · ${info.label}** (\`${sk}\`): ${sn}`);
    }
    for (const item of DATA.actions) {
      const note = (state.notes[item.id] || "").trim();
      if (note) lines.push(`- **${item.title}** (\`${item.frames.join(", ")}\`): ${note}`);
    }
    for (const fn of Object.keys(DATA.pet_frames)) {
      const note = (state.notes["frame:" + fn] || "").trim();
      if (note) lines.push(`- **单帧 \`${fn}\`**: ${note}`);
    }
    if (!lines.length) {
      showToast("还没有填写意见哦");
      return;
    }
    copyText("### 小白像素动作审核意见\n" + lines.join("\n"), `已复制 ${lines.length} 条意见！`);
  };

  buildGrid();
  updateNoteSummary();
}

let lastElapsed = 0;
let startTs = null;
function loop(ts) {
  if (startTs === null) startTs = ts;
  if (state.playing) {
    lastElapsed = (ts - startTs) / 1000;
    drawAll(lastElapsed);
  }
  requestAnimationFrame(loop);
}

initUI();
requestAnimationFrame(loop);
</script>
</body>
</html>
"""


def main() -> int:
    sprites.validate_sprites()
    payload = {
        "pet_frames": sprites.PET_FRAMES,
        "props": sprites.PROP_FRAMES,
        "prop_palettes": sprites.PROP_PALETTES,
        "skins": sprites.SKINS,
        "accessories": sprites.ACCESSORIES,
        "pin_props": sprites.PIN_PROPS,
        "head_anchors": sprites.HEAD_ANCHORS,
        "actions": ACTION_GROUPS,
    }
    out_path = ROOT / "docs" / "review_studio.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html = HTML_TEMPLATE.replace(
        "__SPRITE_DATA__", json.dumps(payload, ensure_ascii=False)
    )
    out_path.write_text(html, encoding="utf-8")
    print(f"Generated {out_path} ({len(html):,} bytes, {len(sprites.PET_FRAMES)} frames)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
