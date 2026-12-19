import { h, fill } from "../dom.js";
import { icon } from "../icons.js";
import { printedDate } from "../dates.js";
import { onHold } from "../cards/hold.js";
import { closeContext, openContextRow } from "../cards/context.js";
import { TONES } from "./recipe-card.js";

const GROW_MS = 380;
const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

let panel = null;
let latest = [];
let act = null;

function pop(button) {
  button.classList.remove("round-pop");
  void button.offsetWidth;
  button.classList.add("round-pop");
}

function binner(warning) {
  const max = warning.stock_ids.length;
  const row = h("div", { class: "actions-row" });
  let count = 0;

  const trash = () =>
    h("button", {
      class: "round round-primary",
      type: "button",
      "aria-label": "Trashed",
      onclick: (e) => {
        e.stopPropagation();
        count = 1;
        render();
      },
    }, icon("trash-2"));

  const counter = () =>
    h("button", {
      class: "round round-count",
      type: "button",
      "aria-label": `Trash ${count} of ${max}`,
      onclick: (e) => {
        e.stopPropagation();
        count = Math.min(count + 1, max);
        render();
        pop(row.querySelector(".round-count"));
      },
    }, String(count));

  const confirm = () =>
    h("button", {
      class: "round round-primary",
      type: "button",
      "aria-label": `Bin ${count}`,
      onclick: async (e) => {
        e.stopPropagation();
        closeContext();
        await act.binned(warning.stock_ids.slice(0, count));
      },
    }, icon("check"));

  const render = () => fill(row, count === 0 ? trash() : [counter(), confirm()]);
  render();
  return row;
}

function place(warning) {
  return warning.place === "fridge" ? "fridge" : "cupboard";
}

function tile(warning) {
  const tone = (warning.ingredient_id ?? warning.stock_ids[0]) % TONES;
  const el = h(
    "li",
    { class: "tile warning-tile" },
    h("div", { class: `tile-image tone-${tone}`, "aria-hidden": "true" }),
    h(
      "div",
      { class: "tile-body" },
      h("span", { class: "tile-name" }, warning.name),
      h("span", { class: "tile-qty" }, `${warning.stock_ids.length} in the ${place(warning)}`),
      h("span", { class: "warning-date" }, warning.expires ? `Expired ${printedDate(warning.expires)}` : "Gone off, no date"),
    ),
  );
  onHold(el, () => openContextRow(el, binner(warning)));
  return el;
}

function body() {
  if (!latest.length) return h("p", { class: "empty warnings-empty" }, "Nothing out of date.");
  return h("ul", { class: "tile-grid" }, latest.map(tile));
}

function origin(hazard) {
  const r = hazard.getBoundingClientRect();
  return `${r.left + r.width / 2}px ${r.top + r.height / 2}px`;
}

async function closeWarnings(hazard) {
  if (!panel) return;
  const layer = panel.layer;
  panel = null;
  closeContext();
  if (!document.querySelector(".expand-layer")) document.documentElement.classList.remove("page-locked");
  if (!still()) {
    await layer.animate(
      [{ clipPath: `circle(150% at ${origin(hazard)})` }, { clipPath: `circle(0 at ${origin(hazard)})` }],
      { duration: GROW_MS, easing: "ease-in" },
    ).finished;
  }
  layer.remove();
  hazard.classList.remove("hazard-hidden");
}

function openWarnings(hazard) {
  if (panel) return;
  const grid = h("div", { class: "warnings-body" }, body());
  const close = h("button", { class: "round expanded-close", type: "button", "aria-label": "Close", onclick: () => closeWarnings(hazard) }, icon("x"));
  const layer = h(
    "div",
    { class: "warnings-layer", role: "dialog", "aria-modal": "true", "aria-label": "Out of date" },
    h("h2", { class: "warnings-title" }, "Out of date"),
    grid,
    close,
  );
  panel = { layer, grid, hazard };
  document.body.append(layer);
  document.documentElement.classList.add("page-locked");
  hazard.classList.add("hazard-hidden");
  if (!still()) {
    layer.animate(
      [{ clipPath: `circle(0 at ${origin(hazard)})` }, { clipPath: `circle(150% at ${origin(hazard)})` }],
      { duration: GROW_MS, easing: "cubic-bezier(0.2, 0.7, 0.2, 1)" },
    );
  }
}

export function closeWarningsPanel() {
  if (panel) return closeWarnings(panel.hazard);
}

export function renderWarnings(hazard, warnings, actions) {
  latest = warnings;
  act = actions;
  hazard.hidden = warnings.length === 0;
  fill(hazard, icon("triangle-alert"), h("span", { class: "hazard-count" }, String(warnings.length)));
  hazard.setAttribute("aria-label", `${warnings.length} warnings`);
  hazard.onclick = () => openWarnings(hazard);
  if (panel) fill(panel.grid, body());
}

document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || !panel) return;
  e.stopImmediatePropagation();
  closeWarnings(panel.hazard);
}, true);
