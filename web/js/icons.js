import { h } from "./dom.js";

export function icon(name) {
  return h("span", { class: "icon", style: `--icon: url("/icons/${name}.svg")`, "aria-hidden": "true" });
}
