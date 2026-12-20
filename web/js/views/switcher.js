import { fill } from "../dom.js";
import { segmented } from "./segmented.js";

const VIEWS = [
  { key: "pantry", label: "Pantry" },
  { key: "recipes", label: "Recipes" },
  { key: "plan", label: "Plan" },
];
let current = "pantry";

export function renderSwitcher(target, panels) {
  const draw = () => {
    for (const { key } of VIEWS) panels[key].hidden = key !== current;
    fill(target, segmented(VIEWS, current, (key) => { current = key; draw(); }));
  };
  draw();
}
