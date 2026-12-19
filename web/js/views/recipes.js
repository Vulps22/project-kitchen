import { h, fill } from "../dom.js";
import { onHold } from "../cards/hold.js";
import { openContext } from "../cards/context.js";
import { TONES, meta, openRecipe, planActions, recipeActions } from "./recipe-card.js";

let tonightId = null;

const isTonight = (recipe) => recipe.id === tonightId;
const menu = (recipe, actions) => (isTonight(recipe) ? recipeActions : planActions)(recipe, actions);
const label = (recipe) => eyebrow(recipe, isTonight(recipe))[0];

function eyebrow(recipe, tonight) {
  if (tonight) return ["Tonight", "eyebrow-plan"];
  if (recipe.opinion === "liked") return ["One you like", "eyebrow-liked"];
  return [null, ""];
}

function readiness(recipe) {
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
    h("div", { class: `feature-image tone-${tone}`, "aria-hidden": "true" }),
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

export function renderRecipes(target, recipes, tonight, actions) {
  tonightId = tonight;
  fill(target, h("ul", { class: "recipe-grid" }, recipes.map((r) => recipeTile(r, actions))));
}
