import { h } from "../dom.js";
import { icon } from "../icons.js";

const FOLD_MS = 160;
const GROW_MS = 300;
const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

let current = null;

function fromRect(frame, rect) {
  const target = frame.getBoundingClientRect();
  const dx = rect.left + rect.width / 2 - (target.left + target.width / 2);
  const dy = rect.top + rect.height / 2 - (target.top + target.height / 2);
  return `translate(${dx}px, ${dy}px) scale(${rect.width / target.width}, ${rect.height / target.height})`;
}

export async function closeExpanded() {
  if (!current) return;
  const { layer, frame, source } = current;
  current = null;
  if (!document.querySelector(".sheet")) document.documentElement.classList.remove("page-locked");
  layer.classList.remove("expand-open");
  if (!still() && source?.isConnected) {
    await frame.animate(
      [{ transform: "none" }, { transform: `${fromRect(frame, source.getBoundingClientRect())} rotateY(-90deg)` }],
      { duration: GROW_MS, easing: "ease-in" },
    ).finished;
    layer.remove();
    source.style.visibility = "";
    source.animate([{ rotate: "y 90deg" }, { rotate: "y 0deg" }], { duration: FOLD_MS, easing: "ease-out" });
    return;
  }
  layer.remove();
  if (source) source.style.visibility = "";
}

export function replaceExpanded(handle, content) {
  if (current !== handle) return;
  const top = handle.scroller.scrollTop;
  handle.scroller.replaceChildren(...[content].flat().filter(Boolean));
  handle.scroller.scrollTop = top;
}

async function animateOpen(handle) {
  const { layer, frame, source } = handle;
  if (!still() && source?.isConnected) {
    await source.animate([{ rotate: "y 0deg" }, { rotate: "y 90deg" }], { duration: FOLD_MS, easing: "ease-in" }).finished;
    source.style.visibility = "hidden";
  }
  if (current !== handle) return;
  document.body.append(layer);
  document.documentElement.classList.add("page-locked");
  requestAnimationFrame(() => layer.classList.add("expand-open"));
  if (!still() && source?.isConnected) {
    frame.animate(
      [{ transform: `${fromRect(frame, source.getBoundingClientRect())} rotateY(-90deg)` }, { transform: "none" }],
      { duration: GROW_MS, easing: "cubic-bezier(0.2, 0.7, 0.2, 1)" },
    );
  }
}

export function refreshExpanded() {
  return current?.reload?.();
}

export function openExpanded(source, content, reload = null) {
  closeExpanded();
  const scroller = h("div", { class: "expanded-scroll" }, content);
  const close = h("button", { class: "round expanded-close", type: "button", "aria-label": "Close", onclick: closeExpanded }, icon("x"));
  const frame = h("div", { class: "expanded", role: "dialog", "aria-modal": "true", onclick: (e) => e.stopPropagation() }, scroller, close);
  const layer = h("div", { class: "expand-layer", onclick: closeExpanded }, frame);
  const handle = { layer, frame, scroller, source, reload };
  current = handle;
  animateOpen(handle);
  return handle;
}

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") closeExpanded();
});
