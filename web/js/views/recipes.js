import { h } from "../dom.js";
import { onHold } from "../cards/hold.js";
import { openContext } from "../cards/context.js";
import { TONES, meta, openRecipe, photo, planActions, recipeActions } from "./recipe-card.js";
import { searchView } from "./search.js";

let tonightId = null;

const isTonight = (recipe) => recipe.id === tonightId;
const menu = (recipe, actions) => (isTonight(recipe) ? recipeActions : planActions)(recipe, actions);
const label = (recipe) => eyebrow(recipe, isTonight(recipe))[0];

function eyebrow(recipe, tonight) {
  if (tonight) return ["Tonight", "eyebrow-plan"];
  if (recipe.opinion === "liked") return ["One you like", "eyebrow-liked"];
  return [null, ""];
}

export function readiness(recipe) {
  const missing = recipe.needed - recipe.have;
  if (missing === 0) return h("p", { class: "recipe-ready" }, "Everything in");
  return h("p", { class: "recipe-missing" }, `Missing ${recipe.missing ?? `${missing} ingredients`}`);
}

function recipeTile(recipe, actions) {
  const [text, labelTone] = eyebrow(recipe, isTonight(recipe));
  const tone = recipe.id % TONES;
  const el = h(
    "li",
    { class: "card recipe-tile" },
    photo("feature-image", recipe, tone),
    text && h("p", { class: `eyebrow ${labelTone}` }, text),
    h("h3", { class: "recipe-title" }, recipe.name),
    meta(recipe),
    readiness(recipe),
  );
  el.addEventListener("click", async () => {
    openRecipe(el, await actions.recipe(recipe.id), { label, tone, menu }, actions);
  });
  onHold(el, () => openContext(el, menu(recipe, actions)));
  return el;
}

export const byName = (a, b) => a.name.localeCompare(b.name, "en-GB", { sensitivity: "base", ignorePunctuation: true });
export const searchText = (recipe) => [recipe.name, ...recipe.ingredients].join("\n").toLowerCase();

export function renderRecipes(target, recipes, tonight, actions) {
  tonightId = tonight;
  const show = searchView(target, { label: "Search recipes or ingredients", empty: "No recipe matches that." });
  const entries = [...recipes]
    .sort(byName)
    .map((recipe) => ({
      text: searchText(recipe),
      el: recipeTile(recipe, actions),
    }));
  show(h("ul", { class: "recipe-grid" }, entries.map((e) => e.el)), entries);
}
