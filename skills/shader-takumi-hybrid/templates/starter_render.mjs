import { readFile } from "node:fs/promises";
import { spawn } from "node:child_process";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { performance } from "node:perf_hooks";
import { createCanvas, GlobalFonts, ImageData } from "@napi-rs/canvas";
import { Renderer as TakumiRenderer } from "@takumi-rs/core";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, "..", "..");
const AUDIO_PATH = process.env.VE_AUDIO_WAV || resolve(__dirname, "..", "out", "audio.wav");
const OUT_MP4 = process.env.VE_OUT_MP4 || resolve(__dirname, "..", "out", "hybrid-shader-takumi.mp4");
const PY_BIN = resolve(__dirname, ".venv", "Scripts", "python.exe");
const VFX_SCRIPT = resolve(__dirname, "vfx_shader.py");

const WIDTH = 1080;
const HEIGHT = 1920;
const VFX_W = 540;
const VFX_H = 960;
const VFX_BYTES = VFX_W * VFX_H * 4;
const FPS = 30;
const TOTAL_FRAMES = 300;

const clamp01 = (x) => Math.max(0, Math.min(1, x));
const range = (t, a, b) => clamp01((t - a) / (b - a));
const easeOutCubic = (x) => 1 - Math.pow(1 - clamp01(x), 3);
const easeInOutCubic = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const easeOutBack = (x, s = 1.45) => {
  const k = clamp01(x) - 1;
  return 1 + (s + 1) * k * k * k + s * k * k;
};

// Read exact byte count from a Node readable stream into target Uint8Array
function createExactReader(stream) {
  let chunks = [];
  let buffered = 0;
  let ended = false;
  let waiter = null;

  stream.on("data", (buf) => {
    chunks.push(buf);
    buffered += buf.length;
    if (waiter && buffered >= waiter.n) {
      const w = waiter;
      waiter = null;
      w.resolve();
    }
  });
  stream.on("end", () => {
    ended = true;
    if (waiter) {
      const w = waiter;
      waiter = null;
      w.reject(new Error(`Unexpected EOF from vfx_shader.py (buffered=${buffered}, needed=${w.n})`));
    }
  });

  return async function readExact(n) {
    if (buffered < n) {
      if (ended) throw new Error("Stream already ended");
      await new Promise((resolve, reject) => {
        waiter = { n, resolve, reject };
      });
    }
    const out = new Uint8Array(n);
    let offset = 0;
    while (offset < n) {
      const head = chunks[0];
      const take = Math.min(head.length, n - offset);
      out.set(head.subarray(0, take), offset);
      offset += take;
      if (take === head.length) chunks.shift();
      else chunks[0] = head.subarray(take);
    }
    buffered -= n;
    return out;
  };
}

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
}

// Convert raw RGBA buffer from Takumi into an offscreen Skia canvas for blazing 350+ fps blits!
function rawToCanvas(raw, w, h) {
  const c = createCanvas(w, h);
  const cx = c.getContext("2d");
  const clamped = new Uint8ClampedArray(raw.buffer, raw.byteOffset, raw.byteLength);
  cx.putImageData(new ImageData(clamped, w, h), 0, 0);
  return c;
}

async function prebakeTakumiAssets() {
  const takumi = new TakumiRenderer();
  const [interReg, interBold, cascadia] = await Promise.all([
    readFile("C:\\Windows\\Fonts\\Inter-Regular-slnt=0.ttf"),
    readFile("C:\\Windows\\Fonts\\Inter-Bold-slnt=0.ttf"),
    readFile("C:\\Windows\\Fonts\\CascadiaMono.ttf"),
  ]);
  await takumi.registerFont({ name: "Inter", data: interReg, weight: 400 });
  await takumi.registerFont({ name: "Inter", data: interBold, weight: 700 });
  await takumi.registerFont({ name: "Cascadia Mono", data: cascadia, weight: 400 });

  // 1. Beat 1 Flexbox badge pill (rendered once by Rust/Takumi!)
  const b1W = 680, b1H = 84;
  const b1Html = `
    <div style="width:${b1W}px;height:${b1H}px;display:flex;align-items:center;justify-content:center;gap:14px;border-radius:42px;background:rgba(15,23,42,0.86);border:2px solid rgba(56,189,248,0.58);font-family:'Cascadia Mono';font-size:25px;color:#e2e8f0;box-sizing:border-box;">
      <span style="width:12px;height:12px;border-radius:6px;background:#34d399;display:flex;"></span>
      <span>ModernGL</span>
      <span style="color:#64748b;">+</span>
      <span style="color:#38bdf8;">Takumi</span>
      <span style="color:#64748b;">+</span>
      <span style="color:#a78bfa;">Skia</span>
    </div>`;
  const b1Raw = await takumi.render(b1Html, { width: b1W, height: b1H, format: "raw", colorScheme: "dark" });

  // 2. Beat 2 Flexbox caption pill
  const b2W = 790, b2H = 82;
  const b2Html = `
    <div style="width:${b2W}px;height:${b2H}px;display:flex;align-items:center;justify-content:center;border-radius:24px;background:rgba(15,23,42,0.88);border:2px solid rgba(52,211,153,0.62);font-family:'Inter';font-weight:700;font-size:30px;color:#f8fafc;box-sizing:border-box;">
      Half-Res GLSL VFX · Full-Res Skia + Takumi UI
    </div>`;
  const b2Raw = await takumi.render(b2Html, { width: b2W, height: b2H, format: "raw", colorScheme: "dark" });

  // 3. Beat 4 Hero Flexbox Glass End Card (Rust-laid-out typography, zero manual coordinate math!)
  const b4W = 860, b4H = 590;
  const b4Html = `
    <div style="width:${b4W}px;height:${b4H}px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:20px;padding:48px;box-sizing:border-box;border-radius:36px;background:linear-gradient(145deg,rgba(18,28,54,0.92),rgba(10,16,34,0.94));border:3px solid rgba(56,189,248,0.72);">
      <div style="display:flex;padding:8px 22px;border-radius:20px;background:rgba(52,211,153,0.14);border:1.5px solid rgba(52,211,153,0.55);font-family:'Cascadia Mono';font-size:22px;color:#34d399;letter-spacing:2px;">
        MULTI-STACK HYBRID READY
      </div>
      <div style="font-family:'Inter';font-weight:700;font-size:80px;color:#f8fafc;letter-spacing:-2px;display:flex;">
        Hybrid Engine
      </div>
      <div style="font-family:'Inter';font-weight:400;font-size:30px;color:#94a3b8;display:flex;">
        GLSL Shaders · Rust Flexbox · Native Skia
      </div>
      <div style="display:flex;gap:14px;margin-top:8px;">
        <div style="padding:10px 20px;border-radius:14px;background:rgba(56,189,248,0.14);border:1px solid rgba(56,189,248,0.45);font-family:'Cascadia Mono';font-size:21px;color:#38bdf8;display:flex;">ModernGL 5.13</div>
        <div style="padding:10px 20px;border-radius:14px;background:rgba(167,139,250,0.14);border:1px solid rgba(167,139,250,0.45);font-family:'Cascadia Mono';font-size:21px;color:#a78bfa;display:flex;">Takumi 2.23</div>
        <div style="padding:10px 20px;border-radius:14px;background:rgba(52,211,153,0.14);border:1px solid rgba(52,211,153,0.45);font-family:'Cascadia Mono';font-size:21px;color:#34d399;display:flex;">Skia 1.2</div>
      </div>
      <div style="font-family:'Cascadia Mono';font-size:21px;color:#64748b;margin-top:6px;display:flex;">
        Zero Browser · Zero Temp Files · Streaming Pipes
      </div>
    </div>`;
  const b4Raw = await takumi.render(b4Html, { width: b4W, height: b4H, format: "raw", colorScheme: "dark" });

  return {
    b1: rawToCanvas(b1Raw, b1W, b1H),
    b2: rawToCanvas(b2Raw, b2W, b2H),
    b4: rawToCanvas(b4Raw, b4W, b4H),
  };
}

function drawRobot(ctx, cx, cy, lt, op) {
  ctx.save();
  ctx.globalAlpha = op;

  // Soft ground shadow
  ctx.fillStyle = "rgba(56,189,248,0.22)";
  ctx.beginPath();
  ctx.ellipse(cx, 1232, 118, 16, 0, 0, Math.PI * 2);
  ctx.fill();

  // Legs + feet
  for (const lx of [cx - 42, cx + 42]) {
    ctx.fillStyle = "#1e293b";
    ctx.strokeStyle = "rgba(56,189,248,0.78)";
    ctx.lineWidth = 3.5;
    roundRect(ctx, lx - 19, cy + 126, 38, 108, 16);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = "#334155";
    ctx.strokeStyle = "rgba(52,211,153,0.82)";
    roundRect(ctx, lx - 28, cy + 224, 56, 32, 14);
    ctx.fill();
    ctx.stroke();
  }

  // Left resting arm
  ctx.save();
  ctx.translate(cx - 98, cy - 12);
  ctx.rotate(0.22 + Math.sin(lt * 3.2) * 0.06);
  ctx.fillStyle = "#1e293b";
  ctx.strokeStyle = "rgba(56,189,248,0.88)";
  ctx.lineWidth = 3.5;
  roundRect(ctx, -18, 0, 36, 122, 18);
  ctx.fill();
  ctx.stroke();
  ctx.restore();

  // Right WAVING arm (shoulder -> elbow -> forearm -> glowing hand outward-right!)
  ctx.save();
  ctx.translate(cx + 96, cy - 14);
  ctx.rotate(1.02 + Math.sin(lt * 8.2) * 0.24);
  ctx.fillStyle = "#1e293b";
  ctx.strokeStyle = "rgba(167,139,250,0.95)";
  ctx.lineWidth = 3.5;
  roundRect(ctx, -18, -108, 36, 122, 18);
  ctx.fill();
  ctx.stroke();

  ctx.translate(0, -96);
  ctx.rotate(-0.35 + Math.sin(lt * 8.2 - 0.55) * 0.42);
  ctx.strokeStyle = "rgba(52,211,153,0.95)";
  roundRect(ctx, -16, -92, 32, 106, 16);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = "rgba(56,189,248,0.28)";
  ctx.beginPath();
  ctx.arc(0, -98, 34, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#34d399";
  ctx.beginPath();
  ctx.arc(0, -98, 20, 0, Math.PI * 2);
  ctx.fill();

  // Wave motion arc
  ctx.strokeStyle = `rgba(56,189,248,${0.4 + 0.4 * Math.abs(Math.sin(lt * 8.2))})`;
  ctx.lineWidth = 3.5;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.arc(0, -98, 48, -Math.PI * 0.85, -Math.PI * 0.30);
  ctx.stroke();
  ctx.restore();

  // Torso
  const tg = ctx.createLinearGradient(cx - 88, cy - 52, cx + 88, cy + 132);
  tg.addColorStop(0, "#1e293b");
  tg.addColorStop(1, "#0f172a");
  ctx.fillStyle = tg;
  ctx.strokeStyle = "rgba(56,189,248,0.92)";
  ctx.lineWidth = 4;
  roundRect(ctx, cx - 88, cy - 52, 176, 184, 32);
  ctx.fill();
  ctx.stroke();

  // Pulsing chest core
  const cr = 22 + Math.sin(lt * 6.0) * 4.5;
  ctx.fillStyle = "rgba(56,189,248,0.34)";
  ctx.beginPath();
  ctx.arc(cx, cy + 38, cr + 16, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#38bdf8";
  ctx.beginPath();
  ctx.arc(cx, cy + 38, cr, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#e0f2fe";
  ctx.beginPath();
  ctx.arc(cx, cy + 38, cr * 0.48, 0, Math.PI * 2);
  ctx.fill();

  // Antenna
  ctx.strokeStyle = "#94a3b8";
  ctx.lineWidth = 5;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(cx, cy - 208);
  ctx.lineTo(cx, cy - 266);
  ctx.stroke();
  ctx.fillStyle = "rgba(167,139,250,0.35)";
  ctx.beginPath();
  ctx.arc(cx, cy - 274, 26, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#a78bfa";
  ctx.beginPath();
  ctx.arc(cx, cy - 274, 13, 0, Math.PI * 2);
  ctx.fill();

  // Head + visor
  ctx.fillStyle = "#0f172a";
  ctx.strokeStyle = "rgba(167,139,250,0.92)";
  ctx.lineWidth = 4;
  roundRect(ctx, cx - 88, cy - 210, 176, 138, 34);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = "#080e1c";
  roundRect(ctx, cx - 66, cy - 186, 132, 84, 22);
  ctx.fill();

  // Blinking eyes + smile
  const blink = (lt > 0.72 && lt < 0.86) || (lt > 1.82 && lt < 1.96) ? 0.14 : 1.0;
  ctx.fillStyle = "#34d399";
  for (const ex of [cx - 30, cx + 30]) {
    roundRect(ctx, ex - 13, cy - 150 - 14 * blink, 26, 28 * blink, 12);
    ctx.fill();
  }
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 4;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.arc(cx, cy - 126, 18, Math.PI * 0.18, Math.PI * 0.82);
  ctx.stroke();

  ctx.restore();
}

async function main() {
  const tStart = performance.now();
  GlobalFonts.registerFromPath("C:\\Windows\\Fonts\\Inter-Regular-slnt=0.ttf", "Inter");
  GlobalFonts.registerFromPath("C:\\Windows\\Fonts\\Inter-Bold-slnt=0.ttf", "Inter");
  GlobalFonts.registerFromPath("C:\\Windows\\Fonts\\CascadiaMono.ttf", "Cascadia Mono");

  const tTak0 = performance.now();
  const takumiAssets = await prebakeTakumiAssets();
  const takumiMs = performance.now() - tTak0;
  console.log(`Takumi prebaked 3 Flexbox RGBA assets in ${(takumiMs / 1000).toFixed(2)}s`);

  // Spawn Stage 1: ModernGL GLSL VFX streamer
  const vfxProc = spawn(PY_BIN, [VFX_SCRIPT], { stdio: ["ignore", "pipe", "pipe"] });
  const vfxClosed = new Promise((res) => vfxProc.once("close", res));
  let glRenderer = "unknown";
  vfxProc.stderr.on("data", (d) => {
    const s = d.toString().trim();
    if (s.startsWith("GL_RENDERER=")) glRenderer = s.slice("GL_RENDERER=".length);
    else if (s) console.error("[vfx]", s);
  });
  const readVfx = createExactReader(vfxProc.stdout);

  // Spawn Stage 3: FFmpeg H.264/AAC encoder
  const ff = spawn(
    "ffmpeg",
    [
      "-y", "-v", "error",
      "-f", "rawvideo", "-pix_fmt", "rgba",
      "-s", `${WIDTH}x${HEIGHT}`, "-r", String(FPS),
      "-i", "pipe:0",
      "-i", AUDIO_PATH,
      "-map", "0:v:0", "-map", "1:a:0",
      "-c:v", "libx264", "-preset", "fast", "-crf", "19",
      "-pix_fmt", "yuv420p",
      "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
      "-shortest", "-movflags", "+faststart",
      OUT_MP4,
    ],
    { stdio: ["pipe", "inherit", "inherit"] }
  );

  const vfxCanvas = createCanvas(VFX_W, VFX_H);
  const vfxCtx = vfxCanvas.getContext("2d");
  const canvas = createCanvas(WIDTH, HEIGHT);
  const ctx = canvas.getContext("2d");
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";

  let vfxReadMs = 0;
  let compMs = 0;
  let pipeMs = 0;

  for (let frame = 0; frame < TOTAL_FRAMES; frame++) {
    const t = frame / FPS;

    const r0 = performance.now();
    const rawVfx = await readVfx(VFX_BYTES);
    vfxReadMs += performance.now() - r0;

    const c0 = performance.now();
    // Blit GPU shader background (half-res -> silky smooth full 1080x1920 upscale!)
    vfxCtx.putImageData(new ImageData(new Uint8ClampedArray(rawVfx.buffer, rawVfx.byteOffset, rawVfx.byteLength), VFX_W, VFX_H), 0, 0);
    ctx.drawImage(vfxCanvas, 0, 0, WIDTH, HEIGHT);

    // Subtle precision line grid (keeps crispness over soft shader aurora)
    ctx.strokeStyle = "rgba(148,163,184,0.042)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let gx = 90; gx < WIDTH; gx += 90) { ctx.moveTo(gx, 0); ctx.lineTo(gx, HEIGHT); }
    for (let gy = 90; gy < HEIGHT; gy += 90) { ctx.moveTo(0, gy); ctx.lineTo(WIDTH, gy); }
    ctx.stroke();

    // Persistent Top HUD (Reels safe zone)
    const beatIdx = t < 2.0 ? 1 : t < 4.5 ? 2 : t < 7.5 ? 3 : 4;
    ctx.fillStyle = "#34d399";
    ctx.beginPath();
    ctx.arc(98, 138, 7, 0, Math.PI * 2);
    ctx.fill();
    ctx.font = "24px 'Cascadia Mono'";
    ctx.fillStyle = "#94a3b8";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText("CANARY v1 · 9:16", 118, 139);

    roundRect(ctx, 728, 114, 262, 48, 24);
    ctx.fillStyle = "rgba(15,23,42,0.82)";
    ctx.fill();
    ctx.strokeStyle = "rgba(56,189,248,0.58)";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.font = "22px 'Cascadia Mono'";
    ctx.fillStyle = "#38bdf8";
    ctx.textAlign = "center";
    ctx.fillText(`BEAT ${beatIdx}/4 · ${t.toFixed(2)}s`, 859, 139);

    // Persistent Bottom Progress Bar
    const by = HEIGHT - 220, bw = WIDTH - 180;
    roundRect(ctx, 90, by, bw, 8, 4);
    ctx.fillStyle = "rgba(148,163,184,0.22)";
    ctx.fill();
    const pw = Math.max(8, bw * (frame / (TOTAL_FRAMES - 1)));
    const pg = ctx.createLinearGradient(90, by, 90 + pw, by);
    pg.addColorStop(0, "#38bdf8");
    pg.addColorStop(1, "#a78bfa");
    roundRect(ctx, 90, by, pw, 8, 4);
    ctx.fillStyle = pg;
    ctx.fill();
    ctx.font = "22px 'Cascadia Mono'";
    ctx.fillStyle = "#64748b";
    ctx.textAlign = "left";
    ctx.fillText("hybrid-shader-takumi", 90, by + 34);
    ctx.textAlign = "right";
    ctx.fillText(`FRAME ${String(frame + 1).padStart(3, "0")} / ${TOTAL_FRAMES}`, 990, by + 34);

    // Beat 1 (0.0-2.0s): Kinetic Title + Counter-Rotating Arcs + Takumi Flexbox Pill
    if (t < 2.15) {
      const op = 1 - range(t, 1.80, 2.12);
      const pop = Math.max(0.001, easeOutBack(range(t, 0.0, 0.55)));
      ctx.save();
      ctx.globalAlpha = op;
      const cx = 540, cy = 940;

      // Crisp orbital rings over GLSL volumetric shockwave halo
      const r1 = 385 * pop, r2 = 436 * pop;
      ctx.strokeStyle = "rgba(56,189,248,0.26)";
      ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(cx, cy, r1, 0, Math.PI * 2); ctx.stroke();
      ctx.strokeStyle = "rgba(167,139,250,0.20)";
      ctx.beginPath(); ctx.arc(cx, cy, r2, 0, Math.PI * 2); ctx.stroke();

      const a1 = t * 1.4 - 0.6;
      ctx.strokeStyle = "#38bdf8";
      ctx.lineWidth = 6;
      ctx.lineCap = "round";
      ctx.beginPath(); ctx.arc(cx, cy, r1, a1, a1 + Math.PI * 0.72); ctx.stroke();
      ctx.fillStyle = "#f0f9ff";
      ctx.beginPath(); ctx.arc(cx + Math.cos(a1 + Math.PI * 0.72) * r1, cy + Math.sin(a1 + Math.PI * 0.72) * r1, 9, 0, Math.PI * 2); ctx.fill();

      const a2 = -t * 1.15 + 2.2;
      ctx.strokeStyle = "#a78bfa";
      ctx.lineWidth = 4.5;
      ctx.beginPath(); ctx.arc(cx, cy, r2, a2, a2 + Math.PI * 0.55); ctx.stroke();

      ctx.textAlign = "center";
      ctx.font = "26px 'Cascadia Mono'";
      ctx.fillStyle = "#38bdf8";
      ctx.fillText("SPRINT 15 · MULTI-STACK HYBRID", cx, 738);

      ctx.font = "bold 136px 'Inter'";
      ctx.fillStyle = "#f8fafc";
      ctx.fillText("VIDEO", cx, 855);
      const eg = ctx.createLinearGradient(260, 920, 820, 1050);
      eg.addColorStop(0, "#38bdf8");
      eg.addColorStop(0.55, "#a78bfa");
      eg.addColorStop(1, "#34d399");
      ctx.fillStyle = eg;
      ctx.fillText("ENGINE", cx, 995);

      // Blit Takumi-rendered Rust Flexbox badge!
      const bOp = easeOutCubic(range(t, 0.16, 0.62));
      ctx.globalAlpha = op * bOp;
      const byOff = (1 - bOp) * 18;
      ctx.drawImage(takumiAssets.b1, (WIDTH - takumiAssets.b1.width) / 2, 1096 + byOff);
      ctx.restore();
    }
    // Beat 2 (2.0-4.5s): Waving Skia Mascot + GLSL Aura + Takumi Flexbox Pill
    else if (t < 4.58) {
      const lt = t - 2.0;
      const op = easeOutCubic(range(t, 2.0, 2.32)) * (1 - range(t, 4.24, 4.56));
      const enterX = -220 * (1 - easeOutBack(range(lt, 0.0, 0.52)));
      const breath = Math.sin(lt * 3.2) * 6;

      ctx.save();
      ctx.globalAlpha = op;
      ctx.textAlign = "center";
      ctx.font = "26px 'Cascadia Mono'";
      ctx.fillStyle = "#a78bfa";
      ctx.fillText("GLSL AURA + SKIA RIG + TAKUMI UI", 540, 472);
      ctx.font = "bold 64px 'Inter'";
      ctx.fillStyle = "#f8fafc";
      ctx.fillText("Best of Every Stack", 540, 542);
      ctx.restore();

      drawRobot(ctx, 540 + enterX, 965 + breath, lt, op);

      ctx.save();
      ctx.globalAlpha = op;
      ctx.drawImage(takumiAssets.b2, (WIDTH - takumiAssets.b2.width) / 2, 1296);
      ctx.restore();
    }
    // Beat 3 (4.5-7.5s): 3-Node Pipeline + Counter + Bars over Cyber Horizon Shader
    else if (t < 7.58) {
      const lt = t - 4.5;
      const op = easeOutCubic(range(t, 4.5, 4.82)) * (1 - range(t, 7.22, 7.55));
      ctx.save();
      ctx.globalAlpha = op;
      ctx.textAlign = "center";
      ctx.font = "26px 'Cascadia Mono'";
      ctx.fillStyle = "#34d399";
      ctx.fillText("STREAMING ZERO-DISK PIPELINE", 540, 512);
      ctx.font = "bold 60px 'Inter'";
      ctx.fillStyle = "#f8fafc";
      ctx.fillText("GLSL → Skia+Takumi → MP4", 540, 586);

      const py = 820;
      const nodes = [
        [197, "GLSL", "ModernGL VFX", "#38bdf8"],
        [540, "SKIA", "+ Takumi UI", "#a78bfa"],
        [883, "MP4", "H.264 30fps", "#34d399"],
      ];

      // Gap-only connector draw-on + glowing packet dot
      [[305, 432], [648, 775]].forEach(([x0, x1], i) => {
        const ck = easeInOutCubic(range(lt, 0.25 + i * 0.26, 0.88 + i * 0.26));
        ctx.strokeStyle = "rgba(148,163,184,0.28)";
        ctx.lineWidth = 4;
        ctx.lineCap = "round";
        ctx.beginPath(); ctx.moveTo(x0, py); ctx.lineTo(x1, py); ctx.stroke();
        if (ck > 0.01) {
          ctx.strokeStyle = "#38bdf8";
          ctx.lineWidth = 4.5;
          ctx.beginPath(); ctx.moveTo(x0, py); ctx.lineTo(x0 + (x1 - x0) * ck, py); ctx.stroke();
        }
        const flow = (lt * 0.95 + i * 0.4) % 1;
        const dx = x0 + (x1 - x0) * flow;
        ctx.fillStyle = "rgba(56,189,248,0.36)";
        ctx.beginPath(); ctx.arc(dx, py, 15, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = "#e0f2fe";
        ctx.beginPath(); ctx.arc(dx, py, 6.5, 0, Math.PI * 2); ctx.fill();
      });

      nodes.forEach(([nx, title, sub, acc], i) => {
        const nk = easeOutBack(range(lt, 0.06 + i * 0.14, 0.54 + i * 0.14));
        const nw = 216 * nk, nh = 152 * nk;
        roundRect(ctx, nx - nw / 2, py - nh / 2, nw, nh, 22);
        ctx.fillStyle = "rgba(15,23,42,0.88)";
        ctx.fill();
        ctx.strokeStyle = acc;
        ctx.lineWidth = 3;
        ctx.stroke();
        if (nk > 0.45) {
          ctx.textAlign = "center";
          ctx.font = "bold 34px 'Inter'";
          ctx.fillStyle = "#f8fafc";
          ctx.fillText(title, nx, py - 12);
          ctx.font = "19px 'Cascadia Mono'";
          ctx.fillStyle = "#94a3b8";
          ctx.fillText(sub, nx, py + 28);
        }
      });

      // Metric panel
      roundRect(ctx, 92, 982, 896, 266, 28);
      ctx.fillStyle = "rgba(15,23,42,0.88)";
      ctx.fill();
      ctx.strokeStyle = "rgba(56,189,248,0.38)";
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.textAlign = "left";
      ctx.font = "24px 'Cascadia Mono'";
      ctx.fillStyle = "#94a3b8";
      ctx.fillText("TARGET BENCHMARK", 138, 1034);
      const ck = easeOutCubic(range(lt, 0.35, 2.15));
      const num = Math.round(1280 * ck).toLocaleString("en-US");
      const ng = ctx.createLinearGradient(138, 1060, 440, 1170);
      ng.addColorStop(0, "#38bdf8");
      ng.addColorStop(1, "#34d399");
      ctx.font = "bold 96px 'Inter'";
      ctx.fillStyle = ng;
      ctx.fillText(num, 138, 1114);
      ctx.font = "27px 'Inter'";
      ctx.fillStyle = "#cbd5e1";
      ctx.fillText("frames · 3-engine zero-disk pipe", 138, 1192);

      // Staggered rounded gradient bars
      [
        [728, 110, "#38bdf8"],
        [806, 148, "#a78bfa"],
        [884, 184, "#34d399"],
      ].forEach(([bx, maxH, col], i) => {
        const bk = easeOutBack(range(lt, 0.62 + i * 0.14, 1.28 + i * 0.14));
        const bh = Math.max(10, maxH * bk);
        const bg = ctx.createLinearGradient(bx, 1212 - bh, bx, 1212);
        bg.addColorStop(0, col);
        bg.addColorStop(1, "rgba(30,41,59,0.85)");
        roundRect(ctx, bx - 24, 1212 - bh, 48, bh, 12);
        ctx.fillStyle = bg;
        ctx.fill();
      });

      ctx.restore();
    }
    // Beat 4 (7.5-10.0s): Layered Takumi Rust Flexbox Hero Card + Diagonal Clipped Sheen
    else {
      const lt = t - 7.5;
      const op = easeOutCubic(range(t, 7.5, 7.85)) * (1 - range(t, 9.55, 9.98));
      const lift = (1 - easeOutCubic(range(lt, 0.0, 0.65))) * 110;
      const cw = takumiAssets.b4.width, ch = takumiAssets.b4.height;
      const cx = (WIDTH - cw) / 2, cy = 645 + lift;

      ctx.save();
      ctx.globalAlpha = op;
      // Offset back cards
      for (const [dx, dy, a, scol] of [[38, 42, 0.34, "rgba(52,211,153,0.34)"], [19, 21, 0.54, "rgba(167,139,250,0.44)"]]) {
        roundRect(ctx, cx + dx, cy + dy, cw, ch, 36);
        ctx.fillStyle = `rgba(15,23,42,${a})`;
        ctx.fill();
        ctx.strokeStyle = scol;
        ctx.lineWidth = 2;
        ctx.stroke();
      }

      // Blit Takumi Flexbox glass hero card!
      ctx.drawImage(takumiAssets.b4, cx, cy);

      // Diagonal specular sheen clipped strictly to the rounded card
      roundRect(ctx, cx, cy, cw, ch, 36);
      ctx.clip();
      const sx = cx - 80 + ((lt * 480) % 1120);
      ctx.fillStyle = "rgba(255,255,255,0.055)";
      ctx.beginPath();
      ctx.moveTo(sx, cy);
      ctx.lineTo(sx + 135, cy);
      ctx.lineTo(sx - 65, cy + ch);
      ctx.lineTo(sx - 200, cy + ch);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    compMs += performance.now() - c0;

    const p0 = performance.now();
    const raw = canvas.data();
    if (!ff.stdin.write(raw)) {
      await new Promise((res) => ff.stdin.once("drain", res));
    }
    pipeMs += performance.now() - p0;

    if ((frame + 1) % 60 === 0 || frame + 1 === TOTAL_FRAMES) {
      console.log(`Rendered ${frame + 1}/${TOTAL_FRAMES} frames (${((performance.now() - tStart) / 1000).toFixed(2)}s elapsed)`);
    }
  }

  ff.stdin.end();
  await new Promise((res, rej) => ff.once("close", (code) => (code === 0 ? res() : rej(new Error(`ffmpeg exited ${code}`)))));
  await vfxClosed;

  const totalS = (performance.now() - tStart) / 1000;
  console.log(`GL_RENDERER: ${glRenderer}`);
  console.log(`DONE: ${OUT_MP4}`);
  console.log(
    `TIME: total=${totalS.toFixed(2)}s | takumi_prebake=${(takumiMs / 1000).toFixed(2)}s | vfx_read=${(vfxReadMs / 1000).toFixed(2)}s | skia_comp=${(compMs / 1000).toFixed(2)}s | pipe_write=${(pipeMs / 1000).toFixed(2)}s | avg_fps=${(TOTAL_FRAMES / totalS).toFixed(1)}`
  );
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
