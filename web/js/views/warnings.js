import { h, fill } from "../dom.js";
import { icon } from "../icons.js";
import { printedDate } from "../dates.js";
import { onHold } from "../cards/hold.js";
import { closeContext, openContextRow } from "../cards/context.js";
import { openSheet } from "../cards/sheet.js";
import { TONES } from "./recipe-card.js";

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

function content() {
  return [
    h("h2", { class: "sheet-title" }, "Out of date"),
    latest.length ? h("ul", { class: "tile-grid" }, latest.map(tile)) : h("p", { class: "empty warnings-empty" }, "Nothing out of date."),
  ];
}

function openWarnings(hazard) {
  if (panel) return;
  panel = openSheet(hazard, { label: "Out of date", onClose: closeWarningsPanel });
  fill(panel.body, content());
}

export function closeWarningsPanel() {
  if (!panel) return;
  const sheet = panel;
  panel = null;
  return sheet.close();
}

export function renderWarnings(hazard, warnings, actions) {
  latest = warnings;
  act = actions;
  hazard.hidden = warnings.length === 0;
  fill(hazard, icon("triangle-alert"), h("span", { class: "hazard-count" }, String(warnings.length)));
  hazard.setAttribute("aria-label", `${warnings.length} warnings`);
  hazard.onclick = () => openWarnings(hazard);
  if (panel) fill(panel.body, content());
}
