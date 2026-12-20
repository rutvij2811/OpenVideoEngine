import { makeProject } from "@motion-canvas/core";
import canary from "./scenes/canary?scene";

export default makeProject({
  scenes: [canary],
  experimentalFeatures: true,
});
