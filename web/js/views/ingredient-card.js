import { h } from "../dom.js";
import { expiryText, expiryTone } from "../dates.js";
import { onHold } from "../cards/hold.js";
import { actionRow, openContext } from "../cards/context.js";
import { openExpanded, replaceExpanded } from "../cards/expand.js";
import { TONES } from "./recipe-card.js";

function tone(card) {
  return (card.id ?? card.packs[0].id) % TONES;
}

function lead(card) {
  return card.packs.find((p) => p.status === "off") ?? card.packs[0];
}

function quantity(card) {
  if (card.packs.length > 1) return `${card.packs.length} packs`;
  return card.packs[0].qty ?? "";
}

function expiry(pack) {
  return h("p", { class: `ingredient-time ${expiryTone(pack.days_left, pack.expires, pack.status)}` },
    expiryText(pack.days_left, pack.expires, pack.status));
}

function ingredientActions(card, actions) {
  const off = card.packs.filter((p) => p.status === "off");
  if (off.length) {
    return [{ icon: "trash-2", label: "Binned", primary: true, run: () => actions.binned(off.map((p) => p.id)) }];
  }
  const pack = card.packs[0];
  return [
    { icon: "trash-2", label: "Binned", run: () => actions.binned([pack.id]) },
    { icon: "check", label: "Used up", primary: true, run: () => actions.usedUp(pack.id) },
    { icon: "package-open", label: "Opened", on: Boolean(pack.opened_at), run: () => actions.opened(pack.id) },
  ];
}

function recipeTile(recipe, actions) {
  const missing = recipe.needed - recipe.have;
  return h(
    "li",
    { class: "mini", onclick: () => actions.focusRecipe(recipe.id) },
    h("div", { class: `mini-image tone-${recipe.id % TONES}`, "aria-hidden": "true" }),
    h("p", { class: "mini-name" }, recipe.name),
    h("p", { class: missing === 0 ? "mini-status time-calm-strong" : "mini-status time-soon" }, missing === 0 ? "Everything in" : `Missing ${recipe.missing}`),
  );
}

function gone(card) {
  return [
    h("div", { class: `expanded-image tone-${tone(card)}` }),
    h("div", { class: "expanded-head" },
      h("h2", { class: "expanded-title" }, card.name),
      h("p", { class: "ingredient-time time-none" }, "None left in the house")),
  ];
}

function back(card, actions, refresh) {
  const pack = lead(card);
  return [
    h("div", { class: `expanded-image tone-${tone(card)}` }),
    h("div", { class: "expanded-head" },
      h("h2", { class: "expanded-title" }, card.name),
      h("p", { class: "meta" }, quantity(card)),
      expiry(pack)),
    actionRow(ingredientActions(card, actions), { after: refresh }),
    card.recipes.length > 0 && h("h3", { class: "expanded-section" }, "Recipes"),
    card.recipes.length > 0 && h("ul", { class: "mini-grid" }, card.recipes.map((r) => recipeTile(r, actions))),
    h("h3", { class: "expanded-section" }, card.packs.length > 1 ? "Packs" : "Pack"),
    h("table", { class: "ingredient-table" },
      h("tbody", {}, card.packs.map((p) => h("tr", {},
        h("td", { class: "cell-name" }, p.item),
        h("td", { class: "cell-qty" }, p.qty ?? ""),
        h("td", { class: "cell-qty" }, p.place === "cupboard" ? "Cupboard" : "Fridge"),
        h("td", { class: `cell-time ${expiryTone(p.days_left, p.expires, p.status)}` },
          [expiryText(p.days_left, p.expires, p.status), p.opened_at && " · opened"].filter(Boolean).join("")))))),
  ];
}

export function ingredientCard(card, actions) {
  const pack = lead(card);
  const el = h(
    "li",
    { class: "tile" },
    h("div", { class: `tile-image tone-${tone(card)}`, "aria-hidden": "true" }),
    h("div", { class: "tile-body" },
      h("p", { class: "tile-name" }, card.name),
      h("p", { class: "tile-qty" }, quantity(card)),
      expiry(pack)),
  );
  el.addEventListener("click", () => {
    let handle = null;
    const refresh = async () => {
      const fresh = await actions.ingredient(card);
      replaceExpanded(handle, fresh ? build(fresh) : gone(card));
    };
    const build = (data) => back(data, actions, refresh);
    handle = openExpanded(el, build(card), refresh);
  });
  onHold(el, () => openContext(el, ingredientActions(card, actions)));
  return el;
}
