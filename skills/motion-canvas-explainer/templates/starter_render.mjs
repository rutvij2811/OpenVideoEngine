import http from "node:http";
import { spawn } from "node:child_process";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { performance } from "node:perf_hooks";
import { createServer as createViteServer } from "vite";
import { chromium } from "playwright-core";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, "..", "..");
const AUDIO_PATH = process.env.VE_AUDIO_WAV || resolve(__dirname, "..", "out", "audio.wav");
const OUT_MP4 = process.env.VE_OUT_MP4 || resolve(__dirname, "..", "out", "motion-canvas.mp4");
const SYSTEM_CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

const WIDTH = 1080;
const HEIGHT = 1920;
const FPS = 30;
const TOTAL_FRAMES = 300;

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

  // Dedicated loopback receiver for raw RGBA frames (CORS-enabled, zero Vite middleware conflict)
  const receiver = http.createServer((req, res) => {
    res.setHeader("Access-Control-Allow-Origin", "*");
    res.setHeader("Access-Control-Allow-Methods", "POST, OPTIONS");
    res.setHeader("Access-Control-Allow-Headers", "Content-Type");
    if (req.method === "OPTIONS") {
      res.statusCode = 204;
      res.end();
      return;
    }
    if (req.method === "POST" && req.url?.startsWith("/frame/")) {
      const chunks = [];
      req.on("data", (c) => chunks.push(c));
      req.on("end", () => {
        const buf = Buffer.concat(chunks);
        if (!ff.stdin.write(buf)) {
          ff.stdin.once("drain", () => {
            res.statusCode = 200;
            res.end("ok");
          });
        } else {
          res.statusCode = 200;
          res.end("ok");
        }
      });
      return;
    }
    res.statusCode = 404;
    res.end("not found");
  });

  await new Promise((res) => receiver.listen(0, "127.0.0.1", res));
  const receiverUrl = `http://127.0.0.1:${receiver.address().port}`;

  const vite = await createViteServer({
    root: __dirname,
    configFile: resolve(__dirname, "vite.config.ts"),
    server: { host: "127.0.0.1", port: 0, strictPort: false },
    logLevel: "error",
  });
  await vite.listen();
  const url = `http://127.0.0.1:${vite.httpServer.address().port}/export.html`;

  const browser = await chromium.launch({
    executablePath: SYSTEM_CHROME,
    headless: true,
    args: ["--no-sandbox", "--disable-gpu-sandbox"],
  });

  let setupSec = 0;
  let captureSec = 0;

  try {
    const page = await browser.newPage({ viewport: { width: WIDTH, height: HEIGHT } });
    page.on("pageerror", (e) => {
      console.error("[pageerror]", e.message);
      process.exit(1);
    });
    page.on("console", (msg) => {
      if (msg.type() === "error") console.error("[browser]", msg.text());
    });

    await page.goto(url, { waitUntil: "networkidle" });
    await page.waitForFunction(() => window.__mcReady === true || !!window.__mcError, {
      timeout: 30000,
    });
    const mcErr = await page.evaluate(() => window.__mcError);
    if (mcErr) throw new Error(`Motion Canvas init failed:\n${mcErr}`);

    const mcTotal = await page.evaluate(() => window.__mcTotalFrames);
    console.log(`MC  : scene recalculated duration = ${mcTotal} frames`);

    setupSec = (performance.now() - tStart) / 1000;
    const c0 = performance.now();

    for (let frame = 0; frame < TOTAL_FRAMES; frame++) {
      await page.evaluate(
        ([f, ru]) => window.__mcRenderFrame(f, ru),
        [frame, receiverUrl],
      );
      if ((frame + 1) % 60 === 0 || frame === TOTAL_FRAMES - 1) {
        const el = (performance.now() - tStart) / 1000;
        console.log(`Rendered ${frame + 1}/${TOTAL_FRAMES} frames (${el.toFixed(2)}s elapsed)`);
      }
    }
    captureSec = (performance.now() - c0) / 1000;
  } finally {
    await browser.close();
    await vite.close();
    receiver.close();
  }

  ff.stdin.end();
  const rc = await new Promise((res) => ff.on("close", res));
  if (rc !== 0) throw new Error(`ffmpeg exited ${rc}`);

  const totalSec = (performance.now() - tStart) / 1000;
  console.log(`DONE: ${OUT_MP4}`);
  console.log(
    `TIME: total=${totalSec.toFixed(2)}s | setup=${setupSec.toFixed(2)}s | capture=${captureSec.toFixed(2)}s | avg_fps=${(TOTAL_FRAMES / totalSec).toFixed(1)}`,
  );
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
