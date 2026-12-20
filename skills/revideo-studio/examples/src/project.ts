import { makeProject } from "@revideo/core";
import canary from "./scenes/canary?scene";

export default makeProject({
  scenes: [canary],
  settings: {
    shared: {
      size: { x: 1080, y: 1920 },
      background: "#0b1120",
    },
  },
});
