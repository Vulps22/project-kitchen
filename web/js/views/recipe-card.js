import { h } from "../dom.js";
import { expiryText, expiryTone } from "../dates.js";
import { icon } from "../icons.js";
import { actionRow } from "../cards/context.js";
import { openExpanded, replaceExpanded } from "../cards/expand.js";

export const TONES = 6;
const PLACES = [
  { key: "fridge", label: "Fridge" },
  { key: "cupboard", label: "Cupboard" },
  { key: "always", label: "Always in" },
  { key: "missing", label: "Missing" },
];

export function photo(kind, recipe, tone) {
  return h("div", {
    class: `${kind} tone-${tone}${recipe.image ? " has-photo" : ""}`,
    style: recipe.image ? `background-image: url("api/images/${encodeURIComponent(recipe.image)}")` : null,
    "aria-hidden": "true",
  });
}

export function meta(recipe) {
  return h(
    "p",
    { class: "meta" },
    [recipe.source, recipe.card_code, recipe.kcal && `${Math.round(recipe.kcal)} kcal`].filter(Boolean).join(" · "),
  );
}

const like = (recipe, actions) => {
  const on = recipe.opinion === "liked";
  return { icon: "thumbs-up", label: on ? "Unlike" : "Like", on, run: () => actions.opinion(recipe, "liked") };
};

const dislike = (recipe, actions) => {
  const on = recipe.opinion === "disliked";
  return { icon: "thumbs-down", label: on ? "Undo dislike" : "Dislike", on, run: () => actions.opinion(recipe, "disliked") };
};

const missing = (recipe) => recipe.needed - recipe.have > 0;

const shop = (recipe, actions) =>
  ({ icon: "shopping-cart", label: "Add missing to shopping list", primary: true, run: () => actions.shop(recipe) });

export function recipeActions(recipe, actions) {
  return [
    like(recipe, actions),
    missing(recipe) ? shop(recipe, actions) : { icon: "check", label: "Eaten", primary: true, run: () => actions.eaten(recipe) },
    dislike(recipe, actions),
  ];
}

function printed(ingredient, serves) {
  return ingredient.amounts.find((a) => a.serves === serves)?.printed ?? null;
}

function slots(recipe) {
  const serves = Math.min(...recipe.sizes);
  const alternatives = new Map();
  for (const ing of recipe.ingredients) {
    if (ing.alternative_to != null) alternatives.set(ing.alternative_to, [...(alternatives.get(ing.alternative_to) ?? []), ing]);
  }
  return recipe.ingredients
    .filter((ing) => ing.alternative_to == null)
    .map((ing) => {
      const options = [ing, ...(alternatives.get(ing.row) ?? [])];
      const ids = new Set(options.map((o) => o.id));
      const packs = recipe.stock.filter((s) => ids.has(s.ingredient_id) && s.status !== "off");
      return {
        name: options.map((o) => o.name).join(" or "),
        qty: printed(ing, serves),
        pack: packs[0] ?? null,
        packs,
        have: options.some((o) => o.have),
      };
    });
}

function row(slot, tickOff, actions) {
  const pack = slot.pack;
  return h(
    "tr",
    { class: slot.have ? "" : "row-missing" },
    h("td", { class: "cell-name" }, slot.name),
    h("td", { class: "cell-qty" }, slot.qty ?? ""),
    h("td", { class: `cell-time ${pack ? expiryTone(pack.days_left, pack.expires, pack.status) : "time-soon"}` },
      pack ? expiryText(pack.days_left, pack.expires, pack.status) : slot.have ? "" : "missing"),
    tickOff &&
      h("td", { class: "cell-action" },
        pack && h("button", {
          class: "round round-small",
          type: "button",
          "aria-label": `Used up ${slot.name}`,
          onclick: async (e) => {
            const tr = e.currentTarget.closest("tr");
            await actions.usedUp(pack.id);
            tr.classList.add("row-done");
            e.currentTarget.remove();
          },
        }, icon("check"))),
  );
}

export function planActions(recipe, actions) {
  return [
    like(recipe, actions),
    missing(recipe) ? shop(recipe, actions) : { icon: "chef-hat", label: "Cook tonight", primary: true, run: () => actions.choose(recipe.id) },
    dislike(recipe, actions),
  ];
}

export function recipeBack(recipe, { label, tone, tickOff, menu = recipeActions, actions, refresh }) {
  const eyebrow = typeof label === "function" ? label(recipe) : label;
  const groups = Object.fromEntries(PLACES.map((p) => [p.key, []]));
  for (const slot of slots(recipe)) groups[slot.pack ? slot.pack.place : slot.have ? "always" : "missing"].push(slot);
  return [
    photo("expanded-image", recipe, tone),
    h(
      "div",
      { class: "expanded-head" },
      eyebrow && h("p", { class: "eyebrow" }, eyebrow),
      h("h2", { class: "expanded-title" }, recipe.name),
      meta(recipe),
    ),
    !tickOff && actionRow(menu(recipe, actions), { after: refresh }),
    tickOff && h("p", { class: "expanded-note" }, "Tick what got used up."),
    h(
      "table",
      { class: "ingredient-table" },
      PLACES.filter((p) => groups[p.key].length).map((p) =>
        h(
          "tbody",
          {},
          h("tr", { class: "group-row" }, h("th", { colspan: tickOff ? 4 : 3 }, p.label)),
          groups[p.key].map((slot) => row(slot, tickOff, actions)),
        ),
      ),
    ),
  ];
}

export function openRecipe(source, recipe, { label, tone, tickOff, menu }, actions) {
  let handle = null;
  const refresh = async () => replaceExpanded(handle, build(await actions.recipe(recipe.id)));
  const build = (data) => recipeBack(data, { label, tone, tickOff, menu, actions, refresh });
  handle = openExpanded(source, build(recipe), tickOff ? null : refresh);
}
