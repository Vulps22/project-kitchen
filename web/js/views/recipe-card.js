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

const LOAD_AHEAD = "400px";
const shown = new Set();
const show = (el, url) => {
  el.style.backgroundImage = `url("${url}")`;
  shown.add(url);
};
const showWhenNear = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;
    show(entry.target, entry.target.dataset.photo);
    showWhenNear.unobserve(entry.target);
  }
}, { rootMargin: LOAD_AHEAD });

export function photo(kind, recipe, tone) {
  const el = h("div", { class: `${kind} tone-${tone}${recipe.image ? " has-photo" : ""}`, "aria-hidden": "true" });
  if (!recipe.image) return el;
  const url = `api/images/${encodeURIComponent(recipe.image)}`;
  if (shown.has(url)) {
    show(el, url);
  } else {
    el.dataset.photo = url;
    showWhenNear.observe(el);
  }
  return el;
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
  missing(recipe) && { icon: "shopping-cart", label: "Add missing to shopping list", run: () => actions.shop(recipe) };

const craving = (recipe, actions) => ({
  icon: "flag",
  label: recipe.craving ? "No longer fancy this" : "Fancy this soon",
  on: recipe.craving,
  end: true,
  run: () => actions.craving(recipe, !recipe.craving),
});

export function recipeActions(recipe, actions) {
  return [
    like(recipe, actions),
    { icon: "check", label: "Eaten", primary: true, run: () => actions.eaten(recipe) },
    dislike(recipe, actions),
    shop(recipe, actions),
  ].filter(Boolean);
}

function printed(ingredient, serves) {
  return ingredient.amounts.find((a) => a.serves === serves)?.printed ?? null;
}

const PEOPLE = [1, 2, 3, 4];
const SERVES_KEY = "kitchen.serves";
const NUTRIENTS = [
  ["energy_kcal", "Energy", "kcal"],
  ["fat_g", "Fat", "g"],
  ["sat_fat_g", "Saturates", "g"],
  ["carbs_g", "Carbohydrate", "g"],
  ["sugars_g", "Sugars", "g"],
  ["fibre_g", "Fibre", "g"],
  ["protein_g", "Protein", "g"],
  ["salt_g", "Salt", "g"],
];

const people = (n) => `${n} ${n === 1 ? "person" : "people"}`;

function chosenServes(recipe) {
  const wanted = Number(localStorage.getItem(SERVES_KEY)) || null;
  if (!recipe.sizes.length) return null;
  if (wanted == null) return Math.min(...recipe.sizes);
  return recipe.sizes.reduce((best, n) => (Math.abs(n - wanted) < Math.abs(best - wanted) ? n : best));
}

function portions(recipe, serves, onPick) {
  if (!recipe.sizes.length) return null;
  return h("div", { class: "portions", role: "group", "aria-label": "Portions" },
    PEOPLE.map((n) => {
      const printedFor = recipe.sizes.includes(n);
      return h("button", {
        class: `portion${n === serves ? " portion-on" : ""}`,
        type: "button",
        disabled: !printedFor,
        "aria-pressed": String(n === serves),
        "aria-label": printedFor ? people(n) : `${people(n)}: not printed on this recipe`,
        onclick: (e) => {
          e.stopPropagation();
          localStorage.setItem(SERVES_KEY, String(n));
          onPick?.();
        },
      }, Array.from({ length: n }, () => icon("user")));
    }));
}

function nutritionTable(recipe, serves) {
  if (!recipe.nutrition.length) return null;
  const printedFor = recipe.nutrition.reduce((best, n) => (Math.abs(n.serves - serves) < Math.abs(best - serves) ? n.serves : best), recipe.nutrition[0].serves);
  const columns = recipe.nutrition.filter((n) => n.serves === printedFor);
  const heading = (n) => (n.swap ? `With ${n.swap}` : n.variant === "standard" ? "" : n.variant);
  const amount = (value, unit) => (value == null ? "" : `${Number(value.toFixed(unit === "kcal" ? 0 : 2))}${unit === "kcal" ? " kcal" : " g"}`);
  return [
    h("h3", { class: "expanded-section" }, "Nutrition per person"),
    printedFor !== serves && h("p", { class: "expanded-note" }, `As printed for ${people(printedFor)}`),
    h("table", { class: "ingredient-table nutrition-table" },
      columns.length > 1 && h("thead", {}, h("tr", {}, h("th", {}), columns.map((n) => h("th", {}, heading(n) || "As printed")))),
      h("tbody", {}, NUTRIENTS
        .filter(([key]) => columns.some((n) => n[key] != null))
        .map(([key, label, unit]) => h("tr", {},
          h("td", { class: "cell-name" }, label),
          columns.map((n) => h("td", { class: "cell-qty" }, amount(n[key], unit))))))),
  ];
}

function slots(recipe, serves) {
  const alternatives = new Map();
  for (const ing of recipe.ingredients) {
    if (ing.alternative_to != null) alternatives.set(ing.alternative_to, [...(alternatives.get(ing.alternative_to) ?? []), ing]);
  }
  return recipe.ingredients
    .filter((ing) => ing.alternative_to == null)
    .map((ing) => {
      const options = [ing, ...(alternatives.get(ing.row) ?? [])];
      const ids = new Set(options.map((o) => o.id));
      const packs = recipe.stock.filter((s) => s.counts_for.some((id) => ids.has(id)) && s.status !== "off");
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
    { icon: "chef-hat", label: "Cook tonight", primary: true, run: () => actions.choose(recipe.id) },
    dislike(recipe, actions),
    shop(recipe, actions),
  ].filter(Boolean);
}

export function recipeBack(recipe, { label, tone, tickOff, menu = recipeActions, actions, refresh, repaint }) {
  const eyebrow = typeof label === "function" ? label(recipe) : label;
  const serves = chosenServes(recipe);
  const groups = Object.fromEntries(PLACES.map((p) => [p.key, []]));
  for (const slot of slots(recipe, serves)) groups[slot.pack ? slot.pack.place : slot.have ? "always" : "missing"].push(slot);
  return [
    photo("expanded-image", recipe, tone),
    h(
      "div",
      { class: "expanded-head" },
      eyebrow && h("p", { class: "eyebrow" }, eyebrow),
      h("h2", { class: "expanded-title" }, recipe.name),
      meta(recipe),
    ),
    !tickOff && actionRow([...menu(recipe, actions), craving(recipe, actions)], { after: refresh }),
    tickOff && h("p", { class: "expanded-note" }, "Tick what got used up."),
    portions(recipe, serves, repaint),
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
    ...(nutritionTable(recipe, serves) ?? []),
  ];
}

export function openRecipe(source, recipe, { label, tone, tickOff, menu }, actions) {
  let handle = null;
  let current = recipe;
  const refresh = async () => {
    current = await actions.recipe(recipe.id);
    replaceExpanded(handle, build(current));
  };
  const repaint = () => replaceExpanded(handle, build(current));
  const build = (data) => recipeBack(data, { label, tone, tickOff, menu, actions, refresh, repaint });
  handle = openExpanded(source, build(recipe), tickOff ? null : refresh);
}
