import { readFile } from "node:fs/promises";
import { spawn } from "node:child_process";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { performance } from "node:perf_hooks";
import { Renderer } from "@takumi-rs/core";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, "..", "..");
const AUDIO_PATH = process.env.VE_AUDIO_WAV || resolve(__dirname, "..", "out", "audio.wav");
const OUT_MP4 = process.env.VE_OUT_MP4 || resolve(__dirname, "..", "out", "takumi-raster.mp4");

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

// Fixed-seed PRNG (Mulberry32) for deterministic background particles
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
const PARTICLES = Array.from({ length: 24 }, (_, i) => ({
  x: rng() * WIDTH,
  y: rng() * HEIGHT,
  r: 2 + rng() * 5,
  speed: 18 + rng() * 44,
  phase: rng() * Math.PI * 2,
  color: i % 3 === 0 ? "#38bdf8" : i % 3 === 1 ? "#a78bfa" : "#34d399",
}));

// ---------- SVG Character (Beat 2: 2.0-4.5s) ----------
function buildCharacterSvg(t) {
  const localT = t - 2.0;
  // Positive SVG rotation swings the right arm (drawn upward from shoulder) OUT to the right
  const waveAngle = 52 + Math.sin(localT * 8.5) * 24;
  const forearmAngle = -14 + Math.sin(localT * 8.5 - 0.55) * 26;
  const breathY = Math.sin(localT * 3.4) * 5;
  const isBlinking =
    (localT > 0.7 && localT < 0.84) || (localT > 1.85 && localT < 1.98);
  const eyeRy = isBlinking ? 1.8 : 9.5;
  const headTilt = Math.sin(localT * 2.2) * 3.5;

  return `
    <svg width="520" height="580" viewBox="0 0 520 580" xmlns="http://www.w3.org/2000/svg">
      <!-- Ground shadow -->
      <ellipse cx="260" cy="542" rx="${118 + breathY * 1.4}" ry="20" fill="rgba(0,0,0,0.45)" />
      <g transform="translate(0, ${breathY.toFixed(2)})">
        <!-- Legs -->
        <rect x="210" y="395" width="38" height="128" rx="19" fill="#1e293b" stroke="#38bdf8" stroke-width="4" />
        <rect x="272" y="395" width="38" height="128" rx="19" fill="#1e293b" stroke="#38bdf8" stroke-width="4" />
        <!-- Shoes -->
        <rect x="194" y="505" width="60" height="28" rx="14" fill="#38bdf8" />
        <rect x="266" y="505" width="60" height="28" rx="14" fill="#38bdf8" />
        <!-- Left resting arm -->
        <g transform="rotate(${(10 + Math.sin(localT * 3.4) * 4).toFixed(2)} 188 265)">
          <rect x="148" y="255" width="36" height="126" rx="18" fill="#334155" stroke="#64748b" stroke-width="3" />
          <circle cx="166" cy="388" r="20" fill="#f8fafc" />
        </g>
        <!-- Torso -->
        <rect x="182" y="238" width="156" height="176" rx="44" fill="#0f172a" stroke="#a78bfa" stroke-width="5" />
        <rect x="220" y="286" width="80" height="44" rx="14" fill="rgba(56,189,248,0.18)" stroke="#38bdf8" stroke-width="3" />
        <circle cx="260" cy="308" r="9" fill="#34d399" />
        <!-- Right waving arm: shoulder -> forearm -> hand hierarchy -->
        <g transform="translate(334, 266) rotate(${waveAngle.toFixed(2)})">
          <rect x="-18" y="-110" width="36" height="124" rx="18" fill="#334155" stroke="#38bdf8" stroke-width="4" />
          <circle cx="0" cy="0" r="14" fill="#38bdf8" />
          <g transform="translate(0, -104) rotate(${forearmAngle.toFixed(2)})">
            <rect x="-16" y="-96" width="32" height="106" rx="16" fill="#334155" stroke="#a78bfa" stroke-width="4" />
            <circle cx="0" cy="-102" r="24" fill="#f8fafc" stroke="#38bdf8" stroke-width="3" />
            <circle cx="-12" cy="-120" r="6" fill="#f8fafc" />
            <circle cx="0" cy="-126" r="6" fill="#f8fafc" />
            <circle cx="12" cy="-120" r="6" fill="#f8fafc" />
          </g>
        </g>
        <!-- Head -->
        <g transform="translate(260, 152) rotate(${headTilt.toFixed(2)})">
          <!-- Antenna -->
          <line x1="0" y1="-72" x2="0" y2="-106" stroke="#38bdf8" stroke-width="6" stroke-linecap="round" />
          <circle cx="0" cy="-114" r="11" fill="#34d399" />
          <rect x="-78" y="-74" width="156" height="138" rx="46" fill="#0f172a" stroke="#38bdf8" stroke-width="6" />
          <!-- Visor -->
          <rect x="-56" y="-34" width="112" height="58" rx="22" fill="#020617" stroke="#334155" stroke-width="3" />
          <!-- Blinking eyes -->
          <ellipse cx="-26" cy="-5" rx="9" ry="${eyeRy}" fill="#38bdf8" />
          <ellipse cx="26" cy="-5" rx="9" ry="${eyeRy}" fill="#38bdf8" />
          <!-- Smile -->
          <path d="M -20 34 Q 0 50 20 34" fill="none" stroke="#34d399" stroke-width="5" stroke-linecap="round" />
        </g>
      </g>
    </svg>
  `;
}

// ---------- SVG 3-Node Pipeline + Edge Draw-On (Beat 3: 4.5-7.5s) ----------
function buildPipelineSvg(t) {
  const e1 = easeInOutCubic(range(t, 5.10, 5.65));
  const e2 = easeInOutCubic(range(t, 5.45, 6.00));

  // Traveling packet dot pulses across gap 1 (212..348) then gap 2 (552..688)
  const dotActive = t >= 5.35;
  const cycle = ((t - 5.35) * 1.1) % 2;
  const dotX =
    cycle < 1
      ? lerp(212, 348, easeInOutCubic(cycle))
      : lerp(552, 688, easeInOutCubic(cycle - 1));

  return `
    <svg width="900" height="260" viewBox="0 0 900 260" xmlns="http://www.w3.org/2000/svg">
      <line x1="212" y1="130" x2="348" y2="130" stroke="rgba(148,163,184,0.22)" stroke-width="6" stroke-dasharray="10 10" />
      <line x1="552" y1="130" x2="688" y2="130" stroke="rgba(148,163,184,0.22)" stroke-width="6" stroke-dasharray="10 10" />
      <line x1="212" y1="130" x2="${lerp(212, 348, e1).toFixed(1)}" y2="130" stroke="#38bdf8" stroke-width="7" stroke-linecap="round" />
      <line x1="552" y1="130" x2="${lerp(552, 688, e2).toFixed(1)}" y2="130" stroke="#a78bfa" stroke-width="7" stroke-linecap="round" />
      ${
        dotActive
          ? `<circle cx="${dotX.toFixed(1)}" cy="130" r="12" fill="#f8fafc" stroke="#38bdf8" stroke-width="4" />`
          : ""
      }
    </svg>
  `;
}

function buildPipelineHtml(t) {
  const nodes = [
    { label: "INPUT", sub: "HTML / CSS", color: "#38bdf8", s: easeOutBack(range(t, 4.50, 4.92)) },
    { label: "TAKUMI", sub: "Rust Core", color: "#a78bfa", s: easeOutBack(range(t, 4.68, 5.10)) },
    { label: "MP4", sub: "H.264 30fps", color: "#34d399", s: easeOutBack(range(t, 4.86, 5.28)) },
  ];
  const lblAlpha = easeOutCubic(range(t, 5.55, 6.05)).toFixed(3);
  const cards = nodes.map((n) => `
    <div style="
      width:214px;
      height:156px;
      border-radius:28px;
      background:#111827;
      border:5px solid ${n.color};
      display:flex;
      flex-direction:column;
      justify-content:center;
      align-items:center;
      gap:8px;
      transform:scale(${Math.max(0.01, n.s).toFixed(3)});
    ">
      <div style="font-size:32px;font-weight:700;color:#f8fafc;line-height:1;">${n.label}</div>
      <div style="font-family:'Cascadia Mono',monospace;font-size:18px;color:#94a3b8;opacity:${lblAlpha};">${n.sub}</div>
    </div>
  `).join("");
  return `
    <div style="position:relative;width:900px;height:260px;display:flex;align-items:center;justify-content:center;">
      <div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;">${buildPipelineSvg(t)}</div>
      <div style="position:relative;width:900px;display:flex;flex-direction:row;justify-content:space-between;align-items:center;">${cards}</div>
    </div>
  `;
}

// ---------- Per-frame HTML builder ----------
function buildFrameHtml(frame) {
  const t = frame / FPS;

  // Background particles drifting smoothly (deterministic function of t)
  const particleHtml = PARTICLES.map((p) => {
    const y = (p.y - t * p.speed + HEIGHT * 4) % HEIGHT;
    const x = p.x + Math.sin(t * 0.9 + p.phase) * 24;
    const op = (0.14 + 0.14 * Math.sin(t * 2.2 + p.phase)).toFixed(3);
    return `<div style="position:absolute;left:${x.toFixed(1)}px;top:${y.toFixed(1)}px;width:${(p.r * 2).toFixed(1)}px;height:${(p.r * 2).toFixed(1)}px;border-radius:999px;background:${p.color};opacity:${op};"></div>`;
  }).join("");

  // Active beat indicator
  const beatIdx = t < 2.0 ? 1 : t < 4.5 ? 2 : t < 7.5 ? 3 : 4;
  const progressPct = ((frame / (TOTAL_FRAMES - 1)) * 100).toFixed(2);

  // Beat 1: Title Hook (0.0 - 2.0s)
  const b1Out = 1 - easeInOutCubic(range(t, 1.82, 2.08));
  const w1 = easeOutSpring(range(t, 0.0, 0.65));
  const w2 = easeOutSpring(range(t, 0.18, 0.85));
  const ul = easeOutCubic(range(t, 0.35, 0.95));
  const b1Badge = easeOutCubic(range(t, 0.22, 0.72));

  // Beat 2: Character / Rig (2.0 - 4.5s)
  const b2In = easeOutCubic(range(t, 2.0, 2.48));
  const b2Out = 1 - easeInOutCubic(range(t, 4.25, 4.55));
  const b2Op = Math.min(b2In, b2Out);
  const charX = lerp(-260, 0, easeOutBack(range(t, 2.0, 2.55), 1.25));
  const cap2Op = easeOutCubic(range(t, 2.35, 2.8)) * b2Out;

  // Beat 3: Diagram & Data (4.5 - 7.5s)
  const b3In = easeOutCubic(range(t, 4.5, 4.82));
  const b3Out = 1 - easeInOutCubic(range(t, 7.22, 7.55));
  const b3Op = Math.min(b3In, b3Out);
  const countVal = Math.round(1280 * easeOutCubic(range(t, 4.85, 6.65))).toLocaleString("en-US");
  const bar1 = easeOutBack(range(t, 5.15, 5.85), 1.15);
  const bar2 = easeOutBack(range(t, 5.30, 6.00), 1.15);
  const bar3 = easeOutBack(range(t, 5.45, 6.15), 1.15);

  // Beat 4: Depth & End Card (7.5 - 10.0s)
  const b4In = easeOutSpring(range(t, 7.5, 8.35));
  const b4Fade = t < 9.55 ? 1 : 1 - easeInOutCubic(range(t, 9.55, 9.98));
  const b4Op = clamp01(range(t, 7.5, 7.82)) * b4Fade;
  const cardLift = lerp(120, 0, b4In);
  const cardScale = lerp(0.86, 1.0, b4In) * (1 + Math.sin((t - 7.5) * 1.4) * 0.008);
  const shimmerX = lerp(-420, 920, range(t, 8.0, 9.45));

  return `
    <div style="
      position: relative;
      width: ${WIDTH}px;
      height: ${HEIGHT}px;
      overflow: hidden;
      background: linear-gradient(160deg, #0b1120 0%, #0d1117 48%, #11162a 100%);
      font-family: Inter, sans-serif;
      color: #f8fafc;
      display: flex;
      flex-direction: column;
    ">
      <!-- Subtle radial glow accents -->
      <div style="position:absolute;left:-140px;top:160px;width:620px;height:620px;border-radius:999px;background:radial-gradient(circle, rgba(56,189,248,0.20) 0%, rgba(56,189,248,0) 70%);"></div>
      <div style="position:absolute;right:-160px;bottom:220px;width:660px;height:660px;border-radius:999px;background:radial-gradient(circle, rgba(167,139,250,0.22) 0%, rgba(167,139,250,0) 70%);"></div>
      <!-- Subtle vertical grid lines -->
      <div style="position:absolute;inset:0;background-image:linear-gradient(rgba(148,163,184,0.06) 1px, transparent 1px),linear-gradient(90deg, rgba(148,163,184,0.06) 1px, transparent 1px);background-size:90px 90px;"></div>
      ${particleHtml}

      <!-- Persistent Top Safe-Zone Masthead (top >= 220px for focal content, header badge sits cleanly near top) -->
      <div style="
        position: absolute;
        top: 120px;
        left: 90px;
        right: 90px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-family: 'Cascadia Mono', monospace;
        font-size: 24px;
        color: #94a3b8;
        letter-spacing: 0.06em;
      ">
        <div style="display:flex;align-items:center;gap:14px;">
          <div style="width:14px;height:14px;border-radius:999px;background:#34d399;"></div>
          <span>CANARY v1 · 9:16</span>
        </div>
        <div style="padding:8px 18px;border-radius:999px;background:rgba(15,23,42,0.8);border:2px solid rgba(56,189,248,0.4);color:#38bdf8;">
          BEAT ${beatIdx}/4 · ${t.toFixed(2)}s
        </div>
      </div>

      <!-- ===== BEAT 1: TITLE HOOK (0.0 - 2.0s) ===== -->
      ${
        t < 2.15
          ? `
        <div style="
          position: absolute;
          top: 220px;
          bottom: 340px;
          left: 90px;
          right: 90px;
          display: flex;
          flex-direction: column;
          justify-content: center;
          align-items: center;
          opacity: ${b1Out.toFixed(3)};
        ">
          <div style="
            font-family: 'Cascadia Mono', monospace;
            font-size: 28px;
            letter-spacing: 0.22em;
            color: #38bdf8;
            margin-bottom: 34px;
            opacity: ${b1Badge.toFixed(3)};
            transform: translateY(${lerp(24, 0, b1Badge).toFixed(1)}px);
          ">SPRINT 01 · BROWSERLESS RUST</div>

          <div style="
            font-size: 132px;
            font-weight: 800;
            letter-spacing: -0.04em;
            line-height: 1.02;
            color: #f8fafc;
            transform: translateY(${lerp(70, 0, w1).toFixed(1)}px) scale(${lerp(0.84, 1, w1).toFixed(3)});
            opacity: ${clamp01(w1 * 1.4).toFixed(3)};
          ">VIDEO</div>

          <div style="
            font-size: 132px;
            font-weight: 800;
            letter-spacing: -0.04em;
            line-height: 1.02;
            color: #38bdf8;
            transform: translateY(${lerp(70, 0, w2).toFixed(1)}px) scale(${lerp(0.84, 1, w2).toFixed(3)});
            opacity: ${clamp01(w2 * 1.4).toFixed(3)};
          ">ENGINE</div>

          <!-- Accent underline draws left -> right -->
          <div style="
            width: 580px;
            height: 12px;
            margin-top: 38px;
            border-radius: 999px;
            background: rgba(148,163,184,0.18);
            overflow: hidden;
            display: flex;
          ">
            <div style="
              width: ${(ul * 100).toFixed(2)}%;
              height: 100%;
              background: linear-gradient(90deg, #38bdf8 0%, #a78bfa 60%, #34d399 100%);
              border-radius: 999px;
            "></div>
          </div>

          <div style="
            margin-top: 46px;
            padding: 18px 34px;
            border-radius: 18px;
            background: rgba(15,23,42,0.85);
            border: 2px solid rgba(167,139,250,0.45);
            font-family: 'Cascadia Mono', monospace;
            font-size: 32px;
            color: #e2e8f0;
            opacity: ${b1Badge.toFixed(3)};
          ">takumi-raster · @takumi-rs/core</div>
        </div>
      `
          : ""
      }

      <!-- ===== BEAT 2: CHARACTER / RIG (2.0 - 4.5s) ===== -->
      ${
        t >= 1.98 && t < 4.58
          ? `
        <div style="
          position: absolute;
          top: 220px;
          bottom: 340px;
          left: 90px;
          right: 90px;
          display: flex;
          flex-direction: column;
          justify-content: center;
          align-items: center;
          opacity: ${b2Op.toFixed(3)};
        ">
          <div style="
            font-family: 'Cascadia Mono', monospace;
            font-size: 28px;
            color: #a78bfa;
            letter-spacing: 0.14em;
            margin-bottom: 18px;
          ">HIERARCHICAL SVG RIG</div>

          <div style="font-size: 64px; font-weight: 800; letter-spacing: -0.02em; margin-bottom: 36px; text-align:center;">
            Pivot-Driven Wave
          </div>

          <div style="transform: translateX(${charX.toFixed(1)}px);">
            ${buildCharacterSvg(t)}
          </div>

          <div style="
            margin-top: 40px;
            padding: 20px 32px;
            border-radius: 20px;
            background: rgba(15,23,42,0.9);
            border: 2px solid rgba(52,211,153,0.45);
            font-size: 34px;
            font-weight: 600;
            color: #f8fafc;
            opacity: ${cap2Op.toFixed(3)};
            transform: translateY(${lerp(20, 0, cap2Op).toFixed(1)}px);
          ">Shoulder → Elbow → Hand · Breath &amp; Blink</div>
        </div>
      `
          : ""
      }

      <!-- ===== BEAT 3: DIAGRAM & DATA (4.5 - 7.5s) ===== -->
      ${
        t >= 4.48 && t < 7.58
          ? `
        <div style="
          position: absolute;
          top: 220px;
          bottom: 340px;
          left: 90px;
          right: 90px;
          display: flex;
          flex-direction: column;
          justify-content: center;
          align-items: center;
          opacity: ${b3Op.toFixed(3)};
        ">
          <div style="
            font-family: 'Cascadia Mono', monospace;
            font-size: 26px;
            color: #34d399;
            letter-spacing: 0.16em;
            margin-bottom: 14px;
          ">PIPELINE &amp; DATA</div>
          <div style="font-size: 66px; font-weight: 800; letter-spacing: -0.02em; margin-bottom: 44px;">
            Nodes → Edges → Flow
          </div>

          ${buildPipelineHtml(t)}

          <!-- Metric count-up card -->
          <div style="
            width: 100%;
            margin-top: 48px;
            padding: 36px 40px;
            border-radius: 28px;
            background: rgba(15,23,42,0.88);
            border: 2px solid rgba(56,189,248,0.35);
            display: flex;
            flex-direction: row;
            justify-content: space-between;
            align-items: flex-end;
            gap: 28px;
          ">
            <div style="display:flex;flex-direction:column;">
              <div style="font-family:'Cascadia Mono',monospace;font-size:24px;color:#94a3b8;margin-bottom:10px;">TARGET BENCHMARK</div>
              <div style="font-size:96px;font-weight:800;letter-spacing:-0.03em;color:#38bdf8;line-height:1;">${countVal}</div>
              <div style="font-size:28px;color:#cbd5e1;margin-top:10px;">frames · ops / sec</div>
            </div>

            <!-- 3 staggered growing bars -->
            <div style="display:flex;align-items:flex-end;gap:22px;height:180px;">
              <div style="width:54px;height:${Math.max(4, bar1 * 110).toFixed(1)}px;border-radius:12px 12px 4px 4px;background:linear-gradient(180deg,#38bdf8,#0284c7);"></div>
              <div style="width:54px;height:${Math.max(4, bar2 * 148).toFixed(1)}px;border-radius:12px 12px 4px 4px;background:linear-gradient(180deg,#a78bfa,#7c3aed);"></div>
              <div style="width:54px;height:${Math.max(4, bar3 * 180).toFixed(1)}px;border-radius:12px 12px 4px 4px;background:linear-gradient(180deg,#34d399,#059669);"></div>
            </div>
          </div>
        </div>
      `
          : ""
      }

      <!-- ===== BEAT 4: DEPTH & END CARD (7.5 - 10.0s) ===== -->
      ${
        t >= 7.48
          ? `
        <div style="
          position: absolute;
          top: 220px;
          bottom: 340px;
          left: 90px;
          right: 90px;
          display: flex;
          flex-direction: column;
          justify-content: center;
          align-items: center;
          opacity: ${b4Op.toFixed(3)};
        ">
          <!-- Stacked back depth layers (isometric lift feel) -->
          <div style="position:relative;width:820px;height:560px;transform:translateY(${cardLift.toFixed(1)}px) scale(${cardScale.toFixed(3)});">
            <div style="
              position:absolute;inset:0;
              border-radius:40px;
              background:#1e1b4b;
              border:2px solid rgba(167,139,250,0.35);
              transform:translate(36px, 42px) rotate(3deg);
              opacity:0.65;
            "></div>
            <div style="
              position:absolute;inset:0;
              border-radius:40px;
              background:#0f172a;
              border:2px solid rgba(56,189,248,0.45);
              transform:translate(18px, 21px) rotate(1.5deg);
              opacity:0.85;
            "></div>
            <!-- Front hero card -->
            <div style="
              position:absolute;inset:0;
              border-radius:40px;
              background:linear-gradient(145deg,#111c33 0%,#0b1220 100%);
              border:3px solid #38bdf8;
              box-shadow:0 36px 80px rgba(0,0,0,0.65);
              overflow:hidden;
              padding:60px;
              display:flex;
              flex-direction:column;
              justify-content:center;
              align-items:center;
              gap:24px;
            ">
              <!-- Subtle shimmer sweep -->
              <div style="
                position:absolute;
                top:-100px;
                left:${shimmerX.toFixed(1)}px;
                width:180px;
                height:820px;
                background:linear-gradient(90deg, rgba(255,255,255,0), rgba(56,189,248,0.14), rgba(255,255,255,0));
                transform:rotate(18deg);
              "></div>

              <div style="font-family:'Cascadia Mono',monospace;font-size:28px;color:#34d399;letter-spacing:0.18em;">BENCHMARK READY</div>
              <div style="font-size:84px;font-weight:800;letter-spacing:-0.03em;color:#f8fafc;">Takumi</div>
              <div style="font-size:32px;color:#94a3b8;text-align:center;">Rust-Native Flexbox &amp; Grid Rasterizer</div>
              <div style="
                margin-top:14px;
                padding:14px 28px;
                border-radius:999px;
                background:rgba(56,189,248,0.16);
                border:2px solid #38bdf8;
                font-family:'Cascadia Mono',monospace;
                font-size:26px;
                color:#38bdf8;
              ">@takumi-rs/core@2.23.2</div>
              <div style="font-family:'Cascadia Mono',monospace;font-size:24px;color:#64748b;margin-top:8px;">
                Zero Browser · Raw RGBA → FFmpeg
              </div>
            </div>
          </div>
        </div>
      `
          : ""
      }

      <!-- Persistent Bottom Timeline Bar (inside bottom margin zone) -->
      <div style="
        position: absolute;
        bottom: 180px;
        left: 90px;
        right: 90px;
        display: flex;
        flex-direction: column;
        gap: 14px;
      ">
        <div style="width:100%;height:8px;border-radius:999px;background:rgba(148,163,184,0.18);overflow:hidden;">
          <div style="width:${progressPct}%;height:100%;background:linear-gradient(90deg,#38bdf8,#a78bfa,#34d399);"></div>
        </div>
        <div style="display:flex;justify-content:space-between;font-family:'Cascadia Mono',monospace;font-size:22px;color:#64748b;">
          <span>takumi-raster</span>
          <span>FRAME ${String(frame + 1).padStart(3, "0")} / ${TOTAL_FRAMES}</span>
        </div>
      </div>
    </div>
  `;
}

async function main() {
  const tStart = performance.now();
  const renderer = new Renderer();

  // Register crisp local Windows fonts once
  const [interReg, interBold, cascadia] = await Promise.all([
    readFile("C:\\Windows\\Fonts\\Inter-Regular-slnt=0.ttf"),
    readFile("C:\\Windows\\Fonts\\Inter-Bold-slnt=0.ttf"),
    readFile("C:\\Windows\\Fonts\\CascadiaMono.ttf"),
  ]);
  await renderer.registerFont({ name: "Inter", data: interReg, weight: 400 });
  await renderer.registerFont({ name: "Inter", data: interBold, weight: 700 });
  await renderer.registerFont({ name: "Inter", data: interBold, weight: 800 });
  await renderer.registerFont({ name: "Cascadia Mono", data: cascadia, weight: 400 });

  const ffmpegArgs = [
    "-y",
    "-v", "error",
    "-f", "rawvideo",
    "-pix_fmt", "rgba",
    "-s", `${WIDTH}x${HEIGHT}`,
    "-r", String(FPS),
    "-i", "pipe:0",
    "-i", AUDIO_PATH,
    "-map", "0:v:0",
    "-map", "1:a:0",
    "-c:v", "libx264",
    "-preset", "fast",
    "-crf", "18",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-b:a", "192k",
    "-ar", "48000",
    "-ac", "2",
    "-shortest",
    "-movflags", "+faststart",
    OUT_MP4,
  ];

  const ff = spawn("ffmpeg", ffmpegArgs, { stdio: ["pipe", "inherit", "inherit"] });
  let renderMs = 0;

  for (let frame = 0; frame < TOTAL_FRAMES; frame++) {
    const html = buildFrameHtml(frame);
    const f0 = performance.now();
    const raw = await renderer.render(html, {
      width: WIDTH,
      height: HEIGHT,
      format: "raw",
      colorScheme: "dark",
    });
    renderMs += performance.now() - f0;

    if (!ff.stdin.write(raw)) {
      await new Promise((res) => ff.stdin.once("drain", res));
    }
    if ((frame + 1) % 60 === 0 || frame === TOTAL_FRAMES - 1) {
      const elapsed = (performance.now() - tStart) / 1000;
      console.log(`Rendered ${frame + 1}/${TOTAL_FRAMES} frames (${elapsed.toFixed(2)}s elapsed)`);
    }
  }

  ff.stdin.end();
  const exitCode = await new Promise((res) => ff.on("close", res));
  if (exitCode !== 0) {
    throw new Error(`ffmpeg exited with code ${exitCode}`);
  }

  const totalSec = (performance.now() - tStart) / 1000;
  console.log(`DONE: ${OUT_MP4}`);
  console.log(`TIME: total=${totalSec.toFixed(2)}s | takumi_render_only=${(renderMs / 1000).toFixed(2)}s | avg_fps=${(TOTAL_FRAMES / totalSec).toFixed(1)}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
