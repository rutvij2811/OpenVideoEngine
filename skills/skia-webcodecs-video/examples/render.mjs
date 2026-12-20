import { readFile } from "node:fs/promises";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { performance } from "node:perf_hooks";
import { createCanvas, GlobalFonts } from "@napi-rs/canvas";
import {
  Output,
  Mp4OutputFormat,
  FilePathTarget,
  VideoSampleSource,
  VideoSample,
  AudioSampleSource,
  AudioSample,
  QUALITY_HIGH,
} from "mediabunny";
import { registerMediabunnyServer } from "@mediabunny/server";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, "..", "..");
const AUDIO_PATH = process.env.VE_AUDIO_WAV || resolve(__dirname, "..", "out", "audio.wav");
const OUT_MP4 = process.env.VE_OUT_MP4 || resolve(__dirname, "..", "out", "napi-skia-webcodecs.mp4");

const WIDTH = 1080;
const HEIGHT = 1920;
const FPS = 30;
const DURATION_S = 10;
const TOTAL_FRAMES = FPS * DURATION_S; // 300

// ---------- Deterministic math & easing ----------
const clamp01 = (x) => Math.max(0, Math.min(1, x));
const lerp = (a, b, t) => a + (b - a) * t;
const range = (t, t0, t1) => clamp01((t - t0) / (t1 - t0));
const easeOutCubic = (x) => 1 - Math.pow(1 - clamp01(x), 3);
const easeInOutCubic = (x) =>
  x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const easeOutBack = (x, s = 1.65) => {
  const k = clamp01(x) - 1;
  return 1 + (s + 1) * k * k * k + s * k * k;
};
const easeOutSpring = (x) => {
  const t = clamp01(x);
  if (t === 0 || t === 1) return t;
  return 1 - Math.exp(-7.5 * t) * Math.cos(11 * t);
};

// Fixed-seed PRNG (Mulberry32)
function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const rng = mulberry32(20261219);
const PARTICLES = Array.from({ length: 28 }, (_, i) => ({
  x: rng() * WIDTH,
  y: rng() * HEIGHT,
  r: 2 + rng() * 5,
  speed: 18 + rng() * 44,
  phase: rng() * Math.PI * 2,
  color: i % 3 === 0 ? "#38bdf8" : i % 3 === 1 ? "#a78bfa" : "#34d399",
}));

// ---------- Minimal RIFF WAV PCM reader ----------
function parseWavPcmS16(buf) {
  let offset = 12;
  let sampleRate = 48000;
  let channels = 2;
  let dataStart = 44;
  let dataSize = buf.length - 44;
  while (offset + 8 <= buf.length) {
    const id = buf.toString("ascii", offset, offset + 4);
    const size = buf.readUInt32LE(offset + 4);
    if (id === "fmt ") {
      channels = buf.readUInt16LE(offset + 10);
      sampleRate = buf.readUInt32LE(offset + 12);
    } else if (id === "data") {
      dataStart = offset + 8;
      dataSize = size;
      break;
    }
    offset += 8 + size;
  }
  const pcm = new Int16Array(
    buf.buffer.slice(buf.byteOffset + dataStart, buf.byteOffset + dataStart + dataSize),
  );
  return { pcm, sampleRate, channels };
}

// ---------- Canvas drawing helpers ----------
function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
}

function drawBackground(ctx, t, frame) {
  const bg = ctx.createLinearGradient(0, 0, WIDTH * 0.45, HEIGHT);
  bg.addColorStop(0, "#0b1120");
  bg.addColorStop(0.5, "#0d1117");
  bg.addColorStop(1, "#11162a");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);

  // Radial glow orbs
  const g1 = ctx.createRadialGradient(170, 470, 20, 170, 470, 360);
  g1.addColorStop(0, "rgba(56,189,248,0.22)");
  g1.addColorStop(1, "rgba(56,189,248,0)");
  ctx.fillStyle = g1;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);

  const g2 = ctx.createRadialGradient(920, 1380, 20, 920, 1380, 400);
  g2.addColorStop(0, "rgba(167,139,250,0.24)");
  g2.addColorStop(1, "rgba(167,139,250,0)");
  ctx.fillStyle = g2;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);

  // Grid lines
  ctx.strokeStyle = "rgba(148,163,184,0.065)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (let x = 0; x <= WIDTH; x += 90) {
    ctx.moveTo(x, 0);
    ctx.lineTo(x, HEIGHT);
  }
  for (let y = 0; y <= HEIGHT; y += 90) {
    ctx.moveTo(0, y);
    ctx.lineTo(WIDTH, y);
  }
  ctx.stroke();

  // Floating deterministic particles
  for (const p of PARTICLES) {
    const y = (p.y - t * p.speed + HEIGHT * 4) % HEIGHT;
    const x = p.x + Math.sin(t * 0.9 + p.phase) * 24;
    ctx.save();
    ctx.globalAlpha = 0.14 + 0.14 * Math.sin(t * 2.2 + p.phase);
    ctx.fillStyle = p.color;
    ctx.beginPath();
    ctx.arc(x, y, p.r, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  // Masthead
  const beatIdx = t < 2.0 ? 1 : t < 4.5 ? 2 : t < 7.5 ? 3 : 4;
  ctx.fillStyle = "#34d399";
  ctx.beginPath();
  ctx.arc(98, 138, 7, 0, Math.PI * 2);
  ctx.fill();

  ctx.font = "400 24px 'Cascadia Mono'";
  ctx.fillStyle = "#94a3b8";
  ctx.textAlign = "left";
  ctx.textBaseline = "middle";
  ctx.fillText("CANARY v1 · 9:16", 118, 138);

  const chipText = `BEAT ${beatIdx}/4 · ${t.toFixed(2)}s`;
  const chipW = ctx.measureText(chipText).width + 38;
  roundRect(ctx, WIDTH - 90 - chipW, 114, chipW, 48, 24);
  ctx.fillStyle = "rgba(15,23,42,0.82)";
  ctx.fill();
  ctx.strokeStyle = "rgba(56,189,248,0.45)";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.fillStyle = "#38bdf8";
  ctx.textAlign = "center";
  ctx.fillText(chipText, WIDTH - 90 - chipW / 2, 138);

  // Bottom progress bar
  const barW = WIDTH - 180;
  const barY = HEIGHT - 220;
  roundRect(ctx, 90, barY, barW, 8, 4);
  ctx.fillStyle = "rgba(148,163,184,0.18)";
  ctx.fill();

  const prog = frame / (TOTAL_FRAMES - 1);
  if (prog > 0) {
    const pg = ctx.createLinearGradient(90, 0, 90 + barW, 0);
    pg.addColorStop(0, "#38bdf8");
    pg.addColorStop(0.55, "#a78bfa");
    pg.addColorStop(1, "#34d399");
    roundRect(ctx, 90, barY, Math.max(8, barW * prog), 8, 4);
    ctx.fillStyle = pg;
    ctx.fill();
  }

  ctx.font = "400 22px 'Cascadia Mono'";
  ctx.fillStyle = "#64748b";
  ctx.textAlign = "left";
  ctx.fillText("napi-skia-webcodecs", 90, barY + 34);
  ctx.textAlign = "right";
  ctx.fillText(`FRAME ${String(frame + 1).padStart(3, "0")} / ${TOTAL_FRAMES}`, WIDTH - 90, barY + 34);
}

function drawBeat1(ctx, t) {
  const b1Out = 1 - easeInOutCubic(range(t, 1.82, 2.08));
  if (b1Out <= 0.005) return;

  const w1 = easeOutSpring(range(t, 0.0, 0.65));
  const w2 = easeOutSpring(range(t, 0.18, 0.85));
  const ul = easeOutCubic(range(t, 0.35, 0.95));
  const badge = easeOutCubic(range(t, 0.22, 0.72));

  ctx.save();
  ctx.globalAlpha = b1Out;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";

  // Eyebrow
  ctx.save();
  ctx.globalAlpha = b1Out * badge;
  ctx.font = "400 28px 'Cascadia Mono'";
  ctx.fillStyle = "#38bdf8";
  ctx.fillText("SPRINT 02 · BROWSERLESS SKIA", WIDTH / 2, 700 + lerp(24, 0, badge));
  ctx.restore();

  // Headline word 1
  ctx.save();
  ctx.translate(WIDTH / 2, 828 + lerp(70, 0, w1));
  ctx.scale(lerp(0.84, 1, w1), lerp(0.84, 1, w1));
  ctx.globalAlpha = b1Out * clamp01(w1 * 1.4);
  ctx.font = "700 132px 'Inter'";
  ctx.fillStyle = "#f8fafc";
  ctx.fillText("VIDEO", 0, 0);
  ctx.restore();

  // Headline word 2
  ctx.save();
  ctx.translate(WIDTH / 2, 962 + lerp(70, 0, w2));
  ctx.scale(lerp(0.84, 1, w2), lerp(0.84, 1, w2));
  ctx.globalAlpha = b1Out * clamp01(w2 * 1.4);
  ctx.font = "700 132px 'Inter'";
  ctx.fillStyle = "#38bdf8";
  ctx.fillText("ENGINE", 0, 0);
  ctx.restore();

  // Accent underline
  const ulW = 580;
  roundRect(ctx, WIDTH / 2 - ulW / 2, 1068, ulW, 12, 6);
  ctx.fillStyle = "rgba(148,163,184,0.18)";
  ctx.fill();
  if (ul > 0.01) {
    const ug = ctx.createLinearGradient(WIDTH / 2 - ulW / 2, 0, WIDTH / 2 + ulW / 2, 0);
    ug.addColorStop(0, "#38bdf8");
    ug.addColorStop(0.6, "#a78bfa");
    ug.addColorStop(1, "#34d399");
    roundRect(ctx, WIDTH / 2 - ulW / 2, 1068, ulW * ul, 12, 6);
    ctx.fillStyle = ug;
    ctx.fill();
  }

  // Library pill badge
  ctx.save();
  ctx.globalAlpha = b1Out * badge;
  const pillW = 680;
  roundRect(ctx, WIDTH / 2 - pillW / 2, 1126, pillW, 76, 18);
  ctx.fillStyle = "rgba(15,23,42,0.88)";
  ctx.fill();
  ctx.strokeStyle = "rgba(167,139,250,0.48)";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.font = "400 28px 'Cascadia Mono'";
  ctx.fillStyle = "#e2e8f0";
  ctx.fillText("@napi-rs/canvas · mediabunny", WIDTH / 2, 1164);
  ctx.restore();

  ctx.restore();
}

function drawBeat2(ctx, t) {
  const b2In = easeOutCubic(range(t, 2.0, 2.48));
  const b2Out = 1 - easeInOutCubic(range(t, 4.25, 4.55));
  const op = Math.min(b2In, b2Out);
  if (op <= 0.005) return;

  const localT = t - 2.0;
  const charX = lerp(-260, 0, easeOutBack(range(t, 2.0, 2.55), 1.25));
  const capOp = easeOutCubic(range(t, 2.35, 2.8)) * b2Out;
  const breathY = Math.sin(localT * 3.4) * 5;
  const waveAngle = ((52 + Math.sin(localT * 8.5) * 24) * Math.PI) / 180;
  const forearmAngle = ((-14 + Math.sin(localT * 8.5 - 0.55) * 26) * Math.PI) / 180;
  const headTilt = (Math.sin(localT * 2.2) * 3.5 * Math.PI) / 180;
  const isBlinking =
    (localT > 0.7 && localT < 0.84) || (localT > 1.85 && localT < 1.98);
  const eyeRy = isBlinking ? 1.8 : 9.5;

  ctx.save();
  ctx.globalAlpha = op;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";

  ctx.font = "400 28px 'Cascadia Mono'";
  ctx.fillStyle = "#a78bfa";
  ctx.fillText("SKIA CANVAS 2D RIG", WIDTH / 2, 540);

  ctx.font = "700 66px 'Inter'";
  ctx.fillStyle = "#f8fafc";
  ctx.fillText("Pivot-Driven Wave", WIDTH / 2, 622);

  // Character centered at (WIDTH/2 + charX, 710)
  ctx.save();
  ctx.translate(WIDTH / 2 - 260 + charX, 680);

  // Ground shadow
  ctx.fillStyle = "rgba(0,0,0,0.45)";
  ctx.beginPath();
  ctx.ellipse(260, 542, 118 + breathY * 1.4, 20, 0, 0, Math.PI * 2);
  ctx.fill();

  ctx.save();
  ctx.translate(0, breathY);

  // Legs
  for (const lx of [210, 272]) {
    roundRect(ctx, lx, 395, 38, 128, 19);
    ctx.fillStyle = "#1e293b";
    ctx.fill();
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 4;
    ctx.stroke();
  }
  // Shoes
  for (const sx of [194, 266]) {
    roundRect(ctx, sx, 505, 60, 28, 14);
    ctx.fillStyle = "#38bdf8";
    ctx.fill();
  }

  // Left resting arm
  ctx.save();
  ctx.translate(188, 265);
  ctx.rotate(((10 + Math.sin(localT * 3.4) * 4) * Math.PI) / 180);
  roundRect(ctx, -40, -10, 36, 126, 18);
  ctx.fillStyle = "#334155";
  ctx.fill();
  ctx.strokeStyle = "#64748b";
  ctx.lineWidth = 3;
  ctx.stroke();
  ctx.fillStyle = "#f8fafc";
  ctx.beginPath();
  ctx.arc(-22, 123, 20, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Torso
  roundRect(ctx, 182, 238, 156, 176, 44);
  ctx.fillStyle = "#0f172a";
  ctx.fill();
  ctx.strokeStyle = "#a78bfa";
  ctx.lineWidth = 5;
  ctx.stroke();

  roundRect(ctx, 220, 286, 80, 44, 14);
  ctx.fillStyle = "rgba(56,189,248,0.18)";
  ctx.fill();
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 3;
  ctx.stroke();

  ctx.fillStyle = "#34d399";
  ctx.beginPath();
  ctx.arc(260, 308, 9, 0, Math.PI * 2);
  ctx.fill();

  // Right waving arm: shoulder -> forearm -> hand pivot hierarchy
  ctx.save();
  ctx.translate(334, 266);
  ctx.rotate(waveAngle);
  roundRect(ctx, -18, -110, 36, 124, 18);
  ctx.fillStyle = "#334155";
  ctx.fill();
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 4;
  ctx.stroke();
  ctx.fillStyle = "#38bdf8";
  ctx.beginPath();
  ctx.arc(0, 0, 14, 0, Math.PI * 2);
  ctx.fill();

  ctx.translate(0, -104);
  ctx.rotate(forearmAngle);
  roundRect(ctx, -16, -96, 32, 106, 16);
  ctx.fillStyle = "#334155";
  ctx.fill();
  ctx.strokeStyle = "#a78bfa";
  ctx.lineWidth = 4;
  ctx.stroke();

  ctx.fillStyle = "#f8fafc";
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.arc(0, -102, 24, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  for (const [fx, fy] of [[-12, -120], [0, -126], [12, -120]]) {
    ctx.fillStyle = "#f8fafc";
    ctx.beginPath();
    ctx.arc(fx, fy, 6, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();

  // Head
  ctx.save();
  ctx.translate(260, 152);
  ctx.rotate(headTilt);
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 6;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(0, -72);
  ctx.lineTo(0, -106);
  ctx.stroke();
  ctx.fillStyle = "#34d399";
  ctx.beginPath();
  ctx.arc(0, -114, 11, 0, Math.PI * 2);
  ctx.fill();

  roundRect(ctx, -78, -74, 156, 138, 46);
  ctx.fillStyle = "#0f172a";
  ctx.fill();
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 6;
  ctx.stroke();

  roundRect(ctx, -56, -34, 112, 58, 22);
  ctx.fillStyle = "#020617";
  ctx.fill();
  ctx.strokeStyle = "#334155";
  ctx.lineWidth = 3;
  ctx.stroke();

  ctx.fillStyle = "#38bdf8";
  ctx.beginPath();
  ctx.ellipse(-26, -5, 9, eyeRy, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.ellipse(26, -5, 9, eyeRy, 0, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = "#34d399";
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.moveTo(-20, 34);
  ctx.quadraticCurveTo(0, 50, 20, 34);
  ctx.stroke();
  ctx.restore();

  ctx.restore(); // breathY
  ctx.restore(); // char

  // Lower-third caption pill
  ctx.save();
  ctx.globalAlpha = capOp;
  const cy = 1280 + lerp(20, 0, capOp);
  roundRect(ctx, 130, cy - 38, WIDTH - 260, 76, 20);
  ctx.fillStyle = "rgba(15,23,42,0.92)";
  ctx.fill();
  ctx.strokeStyle = "rgba(52,211,153,0.5)";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.font = "600 32px 'Inter'";
  ctx.fillStyle = "#f8fafc";
  ctx.fillText("Shoulder → Elbow → Hand · Breath & Blink", WIDTH / 2, cy);
  ctx.restore();

  ctx.restore();
}

function drawBeat3(ctx, t) {
  const b3In = easeOutCubic(range(t, 4.5, 4.82));
  const b3Out = 1 - easeInOutCubic(range(t, 7.22, 7.55));
  const op = Math.min(b3In, b3Out);
  if (op <= 0.005) return;

  ctx.save();
  ctx.globalAlpha = op;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";

  ctx.font = "400 26px 'Cascadia Mono'";
  ctx.fillStyle = "#34d399";
  ctx.fillText("PIPELINE & DATA", WIDTH / 2, 560);

  ctx.font = "700 66px 'Inter'";
  ctx.fillStyle = "#f8fafc";
  ctx.fillText("Nodes → Edges → Flow", WIDTH / 2, 642);

  // Dashed guide lines
  const py = 830;
  ctx.strokeStyle = "rgba(148,163,184,0.24)";
  ctx.lineWidth = 6;
  ctx.setLineDash([10, 10]);
  ctx.beginPath();
  ctx.moveTo(304, py);
  ctx.lineTo(432, py);
  ctx.moveTo(648, py);
  ctx.lineTo(776, py);
  ctx.stroke();
  ctx.setLineDash([]);

  // Drawn edges
  const e1 = easeInOutCubic(range(t, 5.1, 5.65));
  const e2 = easeInOutCubic(range(t, 5.45, 6.0));
  ctx.lineCap = "round";
  ctx.lineWidth = 7;
  if (e1 > 0.01) {
    ctx.strokeStyle = "#38bdf8";
    ctx.beginPath();
    ctx.moveTo(304, py);
    ctx.lineTo(lerp(304, 432, e1), py);
    ctx.stroke();
  }
  if (e2 > 0.01) {
    ctx.strokeStyle = "#a78bfa";
    ctx.beginPath();
    ctx.moveTo(648, py);
    ctx.lineTo(lerp(648, 776, e2), py);
    ctx.stroke();
  }

  // Traveling signal dot across gaps
  if (t >= 5.35) {
    const cycle = ((t - 5.35) * 1.1) % 2;
    const dotX =
      cycle < 1
        ? lerp(304, 432, easeInOutCubic(cycle))
        : lerp(648, 776, easeInOutCubic(cycle - 1));
    ctx.fillStyle = "#f8fafc";
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.arc(dotX, py, 12, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  }

  // Nodes (dead-center typography via Canvas textAlign='center')
  const lblAlpha = easeOutCubic(range(t, 5.55, 6.05));
  const nodes = [
    { cx: 197, label: "INPUT", sub: "Canvas 2D", color: "#38bdf8", s: easeOutBack(range(t, 4.5, 4.92)) },
    { cx: 540, label: "SKIA", sub: "Mediabunny", color: "#a78bfa", s: easeOutBack(range(t, 4.68, 5.1)) },
    { cx: 883, label: "MP4", sub: "H.264 30fps", color: "#34d399", s: easeOutBack(range(t, 4.86, 5.28)) },
  ];
  for (const n of nodes) {
    const sc = Math.max(0.01, n.s);
    ctx.save();
    ctx.translate(n.cx, py);
    ctx.scale(sc, sc);
    roundRect(ctx, -107, -78, 214, 156, 28);
    ctx.fillStyle = "#111827";
    ctx.fill();
    ctx.strokeStyle = n.color;
    ctx.lineWidth = 5;
    ctx.stroke();

    ctx.font = "700 32px 'Inter'";
    ctx.fillStyle = "#f8fafc";
    ctx.fillText(n.label, 0, -14);

    ctx.globalAlpha = op * lblAlpha;
    ctx.font = "400 18px 'Cascadia Mono'";
    ctx.fillStyle = "#94a3b8";
    ctx.fillText(n.sub, 0, 26);
    ctx.restore();
  }

  // Metric card + 3 staggered bars
  roundRect(ctx, 90, 990, WIDTH - 180, 260, 28);
  ctx.fillStyle = "rgba(15,23,42,0.88)";
  ctx.fill();
  ctx.strokeStyle = "rgba(56,189,248,0.38)";
  ctx.lineWidth = 2;
  ctx.stroke();

  ctx.textAlign = "left";
  ctx.font = "400 24px 'Cascadia Mono'";
  ctx.fillStyle = "#94a3b8";
  ctx.fillText("TARGET BENCHMARK", 136, 1052);

  const countVal = Math.round(1280 * easeOutCubic(range(t, 4.85, 6.65))).toLocaleString("en-US");
  ctx.font = "700 96px 'Inter'";
  ctx.fillStyle = "#38bdf8";
  ctx.fillText(countVal, 136, 1134);

  ctx.font = "400 28px 'Inter'";
  ctx.fillStyle = "#cbd5e1";
  ctx.fillText("frames · ops / sec", 136, 1202);

  const bars = [
    { x: 718, h: 112 * easeOutBack(range(t, 5.15, 5.85), 1.15), c1: "#38bdf8", c2: "#0284c7" },
    { x: 794, h: 150 * easeOutBack(range(t, 5.30, 6.00), 1.15), c1: "#a78bfa", c2: "#7c3aed" },
    { x: 870, h: 184 * easeOutBack(range(t, 5.45, 6.15), 1.15), c1: "#34d399", c2: "#059669" },
  ];
  const base = 1210;
  for (const b of bars) {
    const bh = Math.max(4, b.h);
    const bg = ctx.createLinearGradient(0, base - bh, 0, base);
    bg.addColorStop(0, b.c1);
    bg.addColorStop(1, b.c2);
    roundRect(ctx, b.x, base - bh, 54, bh, [12, 12, 4, 4]);
    ctx.fillStyle = bg;
    ctx.fill();
  }

  ctx.restore();
}

function drawBeat4(ctx, t) {
  if (t < 7.48) return;
  const b4In = easeOutSpring(range(t, 7.5, 8.35));
  const b4Fade = t < 9.55 ? 1 : 1 - easeInOutCubic(range(t, 9.55, 9.98));
  const op = clamp01(range(t, 7.5, 7.82)) * b4Fade;
  const lift = lerp(120, 0, b4In);
  const scale = lerp(0.86, 1.0, b4In) * (1 + Math.sin((t - 7.5) * 1.4) * 0.008);
  const shimmerX = lerp(-480, 960, range(t, 8.0, 9.45));

  ctx.save();
  ctx.globalAlpha = op;
  ctx.translate(WIDTH / 2, 920 + lift);
  ctx.scale(scale, scale);

  const cw = 820;
  const ch = 560;

  // Back layer 2
  ctx.save();
  ctx.translate(36, 42);
  ctx.rotate((3 * Math.PI) / 180);
  ctx.globalAlpha = op * 0.65;
  roundRect(ctx, -cw / 2, -ch / 2, cw, ch, 40);
  ctx.fillStyle = "#1e1b4b";
  ctx.fill();
  ctx.strokeStyle = "rgba(167,139,250,0.4)";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.restore();

  // Back layer 1
  ctx.save();
  ctx.translate(18, 21);
  ctx.rotate((1.5 * Math.PI) / 180);
  ctx.globalAlpha = op * 0.85;
  roundRect(ctx, -cw / 2, -ch / 2, cw, ch, 40);
  ctx.fillStyle = "#0f172a";
  ctx.fill();
  ctx.strokeStyle = "rgba(56,189,248,0.45)";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.restore();

  // Front hero card with shadow + shimmer clip
  ctx.save();
  ctx.shadowColor = "rgba(0,0,0,0.65)";
  ctx.shadowBlur = 50;
  ctx.shadowOffsetY = 26;
  roundRect(ctx, -cw / 2, -ch / 2, cw, ch, 40);
  const cg = ctx.createLinearGradient(-cw / 2, -ch / 2, cw / 2, ch / 2);
  cg.addColorStop(0, "#111c33");
  cg.addColorStop(1, "#0b1220");
  ctx.fillStyle = cg;
  ctx.fill();
  ctx.restore();

  ctx.save();
  roundRect(ctx, -cw / 2, -ch / 2, cw, ch, 40);
  ctx.clip();
  ctx.translate(-cw / 2 + shimmerX, -ch / 2 - 120);
  ctx.rotate((18 * Math.PI) / 180);
  const sg = ctx.createLinearGradient(0, 0, 180, 0);
  sg.addColorStop(0, "rgba(255,255,255,0)");
  sg.addColorStop(0.5, "rgba(56,189,248,0.16)");
  sg.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = sg;
  ctx.fillRect(0, 0, 180, 880);
  ctx.restore();

  roundRect(ctx, -cw / 2, -ch / 2, cw, ch, 40);
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 3;
  ctx.stroke();

  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.font = "400 28px 'Cascadia Mono'";
  ctx.fillStyle = "#34d399";
  ctx.fillText("BENCHMARK READY", 0, -158);

  ctx.font = "700 80px 'Inter'";
  ctx.fillStyle = "#f8fafc";
  ctx.fillText("Skia + Mediabunny", 0, -64);

  ctx.font = "400 32px 'Inter'";
  ctx.fillStyle = "#94a3b8";
  ctx.fillText("Browserless Node Canvas → Native MP4", 0, 24);

  roundRect(ctx, -280, 80, 560, 62, 31);
  ctx.fillStyle = "rgba(56,189,248,0.16)";
  ctx.fill();
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.font = "400 24px 'Cascadia Mono'";
  ctx.fillStyle = "#38bdf8";
  ctx.fillText("@napi-rs/canvas · mediabunny", 0, 111);

  ctx.font = "400 24px 'Cascadia Mono'";
  ctx.fillStyle = "#64748b";
  ctx.fillText("Zero Browser · Zero FFmpeg CLI", 0, 198);

  ctx.restore();
}

async function main() {
  const tStart = performance.now();

  // Register native NodeAV/FFmpeg encoders & decoders into Mediabunny.
  // hardwareContext: null avoids h264_nvenc API 13.1 mismatch on drivers reporting NVENC 13.0.
  registerMediabunnyServer({ hardwareContext: null });

  // Register crisp local fonts in Skia
  GlobalFonts.registerFromPath("C:\\Windows\\Fonts\\Inter-Regular-slnt=0.ttf", "Inter");
  GlobalFonts.registerFromPath("C:\\Windows\\Fonts\\Inter-Bold-slnt=0.ttf", "Inter");
  GlobalFonts.registerFromPath("C:\\Windows\\Fonts\\CascadiaMono.ttf", "Cascadia Mono");

  const canvas = createCanvas(WIDTH, HEIGHT);
  const ctx = canvas.getContext("2d");

  const output = new Output({
    format: new Mp4OutputFormat({ fastStart: "in-memory" }),
    target: new FilePathTarget(OUT_MP4),
  });

  let hwInfo = "auto";
  const videoSource = new VideoSampleSource({
    codec: "avc",
    quality: QUALITY_HIGH,
    hardwareAcceleration: "prefer-software",
    onEncoderConfig: (cfg) => {
      hwInfo = `${cfg.codec} | hw=${cfg.hardwareAcceleration || "default"}`;
    },
  });
  output.addVideoTrack(videoSource, { frameRate: FPS });

  const audioSource = new AudioSampleSource({
    codec: "aac",
    quality: QUALITY_HIGH,
  });
  output.addAudioTrack(audioSource);

  await output.start();

  // Mux shared canary beat-sync WAV directly via AudioSample
  const wavBuf = await readFile(AUDIO_PATH);
  const { pcm, sampleRate, channels } = parseWavPcmS16(wavBuf);
  const audioSample = new AudioSample({
    data: pcm,
    format: "s16",
    numberOfChannels: channels,
    sampleRate,
    timestamp: 0,
  });
  await audioSource.add(audioSample);
  audioSample.close();
  audioSource.close();

  // Render & encode all 300 frames deterministically
  let drawMs = 0;
  let encodeMs = 0;
  const frameDur = 1 / FPS;

  for (let frame = 0; frame < TOTAL_FRAMES; frame++) {
    const t = frame / FPS;
    const d0 = performance.now();
    drawBackground(ctx, t, frame);
    if (t < 2.15) drawBeat1(ctx, t);
    if (t >= 1.98 && t < 4.58) drawBeat2(ctx, t);
    if (t >= 4.48 && t < 7.58) drawBeat3(ctx, t);
    if (t >= 7.48) drawBeat4(ctx, t);
    drawMs += performance.now() - d0;

    const e0 = performance.now();
    const raw = canvas.data();
    const sample = new VideoSample(raw, {
      format: "RGBA",
      codedWidth: WIDTH,
      codedHeight: HEIGHT,
      timestamp: t,
      duration: frameDur,
    });
    await videoSource.add(sample);
    sample.close();
    encodeMs += performance.now() - e0;

    if ((frame + 1) % 60 === 0 || frame === TOTAL_FRAMES - 1) {
      const elapsed = (performance.now() - tStart) / 1000;
      console.log(`Rendered ${frame + 1}/${TOTAL_FRAMES} frames (${elapsed.toFixed(2)}s elapsed)`);
    }
  }

  videoSource.close();
  await output.finalize();

  const totalSec = (performance.now() - tStart) / 1000;
  console.log(`DONE: ${OUT_MP4}`);
  console.log(`ENC : ${hwInfo}`);
  console.log(
    `TIME: total=${totalSec.toFixed(2)}s | skia_draw=${(drawMs / 1000).toFixed(2)}s | mediabunny_encode=${(encodeMs / 1000).toFixed(2)}s | avg_fps=${(TOTAL_FRAMES / totalSec).toFixed(1)}`,
  );
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
