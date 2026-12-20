import { copyFile, mkdir, unlink, rm, rename } from "node:fs/promises";
import { spawn } from "node:child_process";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { performance } from "node:perf_hooks";
import { renderVideo } from "@revideo/renderer";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, "..", "..");
const SRC_AUDIO = process.env.VE_AUDIO_WAV || resolve(__dirname, "..", "out", "audio.wav");
const PUBLIC_DIR = resolve(__dirname, "public");
const LOCAL_AUDIO = resolve(PUBLIC_DIR, "canary_beats.wav");
const OUT_DIR = process.env.VE_OUT_MP4 ? dirname(resolve(process.env.VE_OUT_MP4)) : resolve(__dirname, "..", "out");
const SYSTEM_CHROME = process.env.PUPPETEER_EXECUTABLE_PATH || "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

async function main() {
  const tStart = performance.now();
  await mkdir(PUBLIC_DIR, { recursive: true });
  await copyFile(SRC_AUDIO, LOCAL_AUDIO);

  try {
    // Workaround: @revideo/renderer@0.11.0 interpolates projectFile unescaped into a JS import string on Windows
    const projectFilePosix = resolve(__dirname, "src", "project.ts").replaceAll("\\", "/");
    const outPath = await renderVideo({
      projectFile: projectFilePosix,
      settings: {
        outDir: OUT_DIR,
        outFile: "revideo.mp4",
        workers: 1,
        logProgress: true,
        viteConfig: {
          publicDir: PUBLIC_DIR,
        },
        puppeteer: {
          executablePath: SYSTEM_CHROME,
          args: ["--no-sandbox", "--disable-gpu-sandbox"],
        },
        projectSettings: {
          size: { x: 1080, y: 1920 },
          background: "#0b1120",
          exporter: {
            name: "@revideo/core/ffmpeg",
            options: {
              format: "mp4",
              fastStart: true,
            },
          },
          fps: 30,
          resolutionScale: 1,
        } as any,
      },
    });
    // Mux shared canary_beats.wav losslessly (Revideo 0.11.0 resolves <Audio src> against parent cwd public/ on Windows)
    const tmpMp4 = resolve(OUT_DIR, "revideo.tmp.mp4");
    await new Promise<void>((res, rej) => {
      const ff = spawn(
        "ffmpeg",
        [
          "-y", "-v", "error",
          "-i", outPath,
          "-i", SRC_AUDIO,
          "-map", "0:v:0", "-map", "1:a:0",
          "-c:v", "copy",
          "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
          "-shortest", "-movflags", "+faststart",
          tmpMp4,
        ],
        { stdio: "inherit" },
      );
      ff.on("close", (code) => (code === 0 ? res() : rej(new Error(`ffmpeg mux exited ${code}`))));
    });
    await rename(tmpMp4, outPath);

    const totalSec = (performance.now() - tStart) / 1000;
    console.log(`DONE: ${outPath}`);
    console.log(`TIME: total=${totalSec.toFixed(2)}s | avg_fps=${(300 / totalSec).toFixed(1)}`);
  } finally {
    await unlink(LOCAL_AUDIO).catch(() => {});
    await rm(PUBLIC_DIR, { recursive: true, force: true }).catch(() => {});
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
