import {
  Logger,
  PlaybackManager,
  PlaybackState,
  PlaybackStatus,
  Stage,
  Vector2,
} from "@motion-canvas/core";
import project from "./project";

class NoopTimeEvents {
  onChanged = { subscribe: () => () => {} };
  set() {}
  register() {
    return 0;
  }
}

const WIDTH = 1080;
const HEIGHT = 1920;
const FPS = 30;

declare global {
  interface Window {
    __mcReady: boolean;
    __mcTotalFrames: number;
    __mcRenderFrame: (frame: number, receiverUrl: string) => Promise<void>;
    __mcError?: string;
  }
}

async function init() {
  try {
    await document.fonts.ready;
    const logger = new Logger();
    const playback = new PlaybackManager();
    playback.fps = FPS;
    playback.state = PlaybackState.Rendering;
    const status = new PlaybackStatus(playback);

    const stage = new Stage();
    stage.configure({
      size: new Vector2(WIDTH, HEIGHT),
      resolutionScale: 1,
      colorSpace: "srgb",
      background: "#0b1120",
    });

    const scenes = project.scenes.map((desc) => {
      const SceneClass = desc.klass;
      return new SceneClass({
        ...desc,
        size: new Vector2(WIDTH, HEIGHT),
        resolutionScale: 1,
        logger,
        playback: status,
        timeEventsClass: NoopTimeEvents as any,
        sharedData: {},
        experimentalFeatures: true,
        randomSeed: 20261219,
        meta: desc.meta,
      });
    });

    playback.setup(scenes);
    await playback.recalculate();

    document.body.appendChild(stage.finalBuffer);
    const canvas = stage.finalBuffer;
    const ctx = canvas.getContext("2d")!;

    window.__mcTotalFrames = Math.round(playback.duration);
    await playback.reset();
    window.__mcRenderFrame = async (frame: number, receiverUrl: string) => {
      if (frame > 0) {
        await playback.progress();
      }
      await stage.render(playback.currentScene, playback.previousScene);
      const blob = await new Promise<Blob>((resolve, reject) => {
        canvas.toBlob(
          (b) => (b ? resolve(b) : reject(new Error(`toBlob failed on frame ${frame}`))),
          "image/png",
        );
      });
      const resp = await fetch(`${receiverUrl}/frame/${frame}`, {
        method: "POST",
        headers: { "Content-Type": "image/png" },
        body: blob,
      });
      if (!resp.ok) {
        throw new Error(`POST frame ${frame} failed: HTTP ${resp.status}`);
      }
    };
    window.__mcReady = true;
  } catch (err) {
    window.__mcError = err instanceof Error ? err.stack || err.message : String(err);
    window.__mcReady = false;
  }
}

init();
