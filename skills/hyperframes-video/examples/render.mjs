import { copyFile, unlink } from "node:fs/promises";
import { spawn } from "node:child_process";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { performance } from "node:perf_hooks";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, "..", "..");
const SRC_AUDIO = process.env.VE_AUDIO_WAV || resolve(__dirname, "..", "out", "audio.wav");
const LOCAL_AUDIO = resolve(__dirname, "canary_beats.wav");
const OUT_MP4 = process.env.VE_OUT_MP4 || resolve(__dirname, "..", "out", "hyperframes.mp4");
const CACHE_DIR = process.env.HYPERFRAMES_EXTRACT_CACHE_DIR || ".hf-cache";
const SYSTEM_CHROME = process.env.PUPPETEER_EXECUTABLE_PATH || "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

async function main() {
  const tStart = performance.now();
  await copyFile(SRC_AUDIO, LOCAL_AUDIO);

  const env = {
    ...process.env,
    PUPPETEER_EXECUTABLE_PATH: SYSTEM_CHROME,
    HYPERFRAMES_EXTRACT_CACHE_DIR: CACHE_DIR,
  };

  const args = [
    resolve(__dirname, "node_modules", "hyperframes", "bin", "hyperframes.mjs"),
    "render",
    "--output", OUT_MP4,
    "--fps", "30",
    "--frames-cache-dir", CACHE_DIR,
  ];

  let code = 0;
  try {
    code = await new Promise((res) => {
      const child = spawn(process.execPath, args, { cwd: __dirname, env, stdio: "inherit" });
      child.on("close", res);
    });
  } finally {
    await unlink(LOCAL_AUDIO).catch(() => {});
  }

  if (code !== 0) {
    throw new Error(`hyperframes render exited with code ${code}`);
  }
  const totalSec = (performance.now() - tStart) / 1000;
  console.log(`DONE: ${OUT_MP4}`);
  console.log(`TIME: total=${totalSec.toFixed(2)}s | avg_fps=${(300 / totalSec).toFixed(1)}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
