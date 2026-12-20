import http from "node:http";
import { readFile } from "node:fs/promises";
import { spawn } from "node:child_process";
import { resolve, dirname, extname } from "node:path";
import { fileURLToPath } from "node:url";
import { performance } from "node:perf_hooks";
import { chromium } from "playwright-core";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, "..", "..");
const AUDIO_PATH = process.env.VE_AUDIO_WAV || resolve(__dirname, "..", "out", "audio.wav");
const OUT_MP4 = process.env.VE_OUT_MP4 || resolve(__dirname, "..", "out", "pixijs-webgpu.mp4");
const SYSTEM_CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

const WIDTH = 1080;
const HEIGHT = 1920;
const FPS = 30;
const TOTAL_FRAMES = 300;

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
};

async function main() {
  const tStart = performance.now();

  const ffmpegArgs = [
    "-y", "-v", "error",
    "-f", "image2pipe", "-vcodec", "png", "-r", String(FPS),
    "-i", "pipe:0",
    "-i", AUDIO_PATH,
    "-map", "0:v:0", "-map", "1:a:0",
    "-c:v", "libx264", "-preset", "fast", "-crf", "18",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
    "-shortest", "-movflags", "+faststart",
    OUT_MP4,
  ];
  const ff = spawn("ffmpeg", ffmpegArgs, { stdio: ["pipe", "inherit", "inherit"] });

  const server = http.createServer(async (req, res) => {
    const reqUrl = (req.url || "/").split("?")[0];
    if (req.method === "POST" && reqUrl.startsWith("/frame/")) {
      const chunks = [];
      req.on("data", (c) => chunks.push(c));
      req.on("end", () => {
        const buf = Buffer.concat(chunks);
        if (!ff.stdin.write(buf)) {
          ff.stdin.once("drain", () => { res.statusCode = 200; res.end("ok"); });
        } else {
          res.statusCode = 200; res.end("ok");
        }
      });
      return;
    }
    const rel = reqUrl === "/" ? "index.html" : reqUrl.replace(/^\/+/, "");
    const filePath = resolve(__dirname, rel);
    if (!filePath.startsWith(__dirname)) {
      res.statusCode = 403; res.end("forbidden"); return;
    }
    try {
      const data = await readFile(filePath);
      res.setHeader("Content-Type", MIME[extname(filePath)] || "application/octet-stream");
      res.statusCode = 200;
      res.end(data);
    } catch {
      res.statusCode = 404; res.end("not found");
    }
  });

  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const baseUrl = `http://127.0.0.1:${server.address().port}`;

  const browser = await chromium.launch({
    executablePath: SYSTEM_CHROME,
    headless: true,
    args: [
      "--no-sandbox",
      "--disable-gpu-sandbox",
      "--enable-unsafe-webgpu",
      "--ignore-gpu-blocklist",
    ],
  });

  let setupSec = 0;
  let captureSec = 0;
  let rendererName = "unknown";

  try {
    const page = await browser.newPage({ viewport: { width: WIDTH, height: HEIGHT } });
    page.on("pageerror", (e) => { console.error("[pageerror]", e.message); process.exit(1); });
    page.on("console", (msg) => {
      if (msg.type() === "error") console.error("[browser]", msg.text());
    });

    await page.goto(baseUrl, { waitUntil: "networkidle" });
    await page.waitForFunction(() => window.__ready === true || !!window.__error, { timeout: 30000 });
    const err = await page.evaluate(() => window.__error);
    if (err) throw new Error(err);

    rendererName = await page.evaluate(() => window.__pixiRenderer);
    console.log(`GPU : PixiJS active backend = ${rendererName}`);
    setupSec = (performance.now() - tStart) / 1000;

    const c0 = performance.now();
    for (let frame = 0; frame < TOTAL_FRAMES; frame++) {
      await page.evaluate(([f, ru]) => window.__renderFrame(f, ru), [frame, baseUrl]);
      if ((frame + 1) % 60 === 0 || frame === TOTAL_FRAMES - 1) {
        console.log(`Rendered ${frame + 1}/${TOTAL_FRAMES} frames (${((performance.now() - tStart) / 1000).toFixed(2)}s elapsed)`);
      }
    }
    captureSec = (performance.now() - c0) / 1000;
  } finally {
    await browser.close();
    server.close();
  }

  ff.stdin.end();
  const rc = await new Promise((res) => ff.on("close", res));
  if (rc !== 0) throw new Error(`ffmpeg exited ${rc}`);

  const totalSec = (performance.now() - tStart) / 1000;
  console.log(`DONE: ${OUT_MP4}`);
  console.log(`TIME: total=${totalSec.toFixed(2)}s | setup=${setupSec.toFixed(2)}s | capture=${captureSec.toFixed(2)}s | avg_fps=${(TOTAL_FRAMES / totalSec).toFixed(1)}`);
}

main().catch((err) => { console.error(err); process.exit(1); });
