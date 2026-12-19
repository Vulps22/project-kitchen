import { h } from "../dom.js";
import { icon } from "../icons.js";
import { closeContext } from "./context.js";

const GROW_MS = 380;
const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const open = new Set();

function origin(button) {
  const r = button.getBoundingClientRect();
  return `${r.left + r.width / 2}px ${r.top + r.height / 2}px`;
}

export function openSheet(button, { label, onClose }) {
  const body = h("div", { class: "sheet-body" });
  const close = h("button", { class: "round expanded-close", type: "button", "aria-label": "Close", onclick: () => onClose() }, icon("x"));
  const layer = h("div", { class: "sheet", role: "dialog", "aria-modal": "true", "aria-label": label }, body, close);
  const sheet = {
    layer,
    body,
    onClose,
    async close() {
      if (!open.delete(sheet)) return;
      closeContext();
      if (!document.querySelector(".expand-layer") && !open.size) document.documentElement.classList.remove("page-locked");
      if (!still()) {
        await layer.animate(
          [{ clipPath: `circle(150% at ${origin(button)})` }, { clipPath: `circle(0 at ${origin(button)})` }],
          { duration: GROW_MS, easing: "ease-in" },
        ).finished;
      }
      layer.remove();
      document.documentElement.classList.toggle("sheet-open", open.size > 0);
    },
  };
  open.add(sheet);
  document.body.append(layer);
  document.documentElement.classList.add("page-locked", "sheet-open");
  if (!still()) {
    layer.animate(
      [{ clipPath: `circle(0 at ${origin(button)})` }, { clipPath: `circle(150% at ${origin(button)})` }],
      { duration: GROW_MS, easing: "cubic-bezier(0.2, 0.7, 0.2, 1)" },
    );
  }
  return sheet;
}

document.addEventListener("keydown", (e) => {
  const top = [...open].at(-1);
  if (e.key !== "Escape" || !top) return;
  e.stopImmediatePropagation();
  top.onClose();
}, true);
