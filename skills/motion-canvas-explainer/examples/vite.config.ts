import { defineConfig } from "vite";
import motionCanvas from "@motion-canvas/vite-plugin";

const mcPlugin = (motionCanvas as unknown as { default?: typeof motionCanvas }).default ?? motionCanvas;

export default defineConfig({
  plugins: [mcPlugin({ project: "./src/project.ts" })],
  server: {
    port: 9010,
    strictPort: false,
  },
});
