import { api } from "./api.js";
import { renderAdd } from "./views/add.js";
import { refreshFood } from "./views/add-food.js";
import { advance, expandEaten, renderHero, showFirst, showRecipe } from "./views/hero.js";
import { renderPantry } from "./views/pantry.js";
import { renderPlan } from "./views/plan.js";
import { TONES, openRecipe } from "./views/recipe-card.js";
import { closeExpanded, refreshExpanded } from "./cards/expand.js";
import { closeContext } from "./cards/context.js";
import { whenIdle } from "./idle.js";
import { stickyHero } from "./scrollgate.js";
import { renderRecipes } from "./views/recipes.js";
import { renderSwitcher } from "./views/switcher.js";
import { closeWarningsPanel, renderWarnings } from "./views/warnings.js";

const $ = (id) => document.getElementById(id);
const REFRESH_MS = 60_000;
const IDLE_MS = 5 * 60_000;
const AUTO_STEP_MS = 7_000;
const UNSTICK_FRACTION = 1 / 3;
const RETRY_MS = 5_000;
const SALT_MS = 10_000;

let carouselIds = new Set();

async function load() {
  const [today, cards, recipes, ingredients, warnings, plan] = await Promise.all([
    api.today(), api.carousel(), api.recipes(), api.ingredients(), api.warnings(), api.plan(),
  ]);
  carouselIds = new Set(cards.map((c) => c.id));
  renderHero($("hero"), cards, today, actions);
  renderPantry($("pantry"), ingredients, actions);
  renderWarnings($("hazard"), warnings, actions);
  renderRecipes($("recipes"), recipes, cards.find((c) => c.planned_day === today.date)?.id, actions);
  renderPlan($("plan"), plan, recipes, actions);
}

async function run(task) {
  document.body.classList.add("busy");
  try {
    await task();
    await load();
  } catch (err) {
    showError(err);
  } finally {
    document.body.classList.remove("busy");
  }
}

function toast(message, kind, ms = 4000) {
  const el = document.createElement("p");
  el.className = `toast toast-${kind}`;
  el.textContent = message;
  document.body.append(el);
  setTimeout(() => el.remove(), ms);
}

function showError(err) {
  toast(err.message, "error");
}

const actions = {
  planWeek: () => run(() => api.planWeek()),
  skipMeal: (id) => run(() => api.skipMeal(id)),
  swapMeal: (id) => run(() => api.swapMeal(id)),
  pickMeal: (id, recipeId) => run(() => api.pickMeal(id, recipeId)),
  craving: (recipe, on) => run(() => api.craving(recipe.id, on)),
  opinion: (recipe, opinion) => run(() => api.opinion(recipe.id, recipe.opinion === opinion ? "none" : opinion)),
  eaten: async (recipe) => {
    await run(async () => {
      await api.eaten(recipe.id);
      showFirst();
    });
    expandEaten();
  },
  shop: (recipe) => run(async () => {
    const { added } = await api.shop(recipe.id);
    toast(added ? `Added ${added} to the shopping list` : "Already on the shopping list", "info");
  }),
  usedUp: (stockId) => run(() => api.removeStock(stockId)),
  binned: (stockIds) => run(async () => {
    for (const id of stockIds) await api.removeStock(id);
  }),
  opened: (stockId) => run(() => api.opened(stockId)),
  recipe: (id) => api.recipe(id),
  ingredient: async (card) => (await api.ingredients()).find((c) => (card.id == null ? c.name === card.name : c.id === card.id)) ?? null,
  focusRecipe: async (recipeId) => {
    await closeExpanded();
    if (carouselIds.has(recipeId)) {
      showRecipe(recipeId);
      await load();
      sticky.toTop();
      return;
    }
    const recipe = await api.recipe(recipeId);
    openRecipe(null, recipe, { tone: recipe.id % TONES }, actions);
  },
  api,
  toast,
  added: ({ created }, name) => {
    toast(`${created ? "Added" : "Updated"} ${name}`, "info");
    load().catch(showError);
  },
  choose: (id) => run(async () => {
    const { salt_grinds: grinds } = await api.choose(id);
    if (grinds) toast(`Remember: use ${grinds} grinds of salt`, "info", SALT_MS);
    showRecipe(id);
    if (!document.documentElement.classList.contains("page-locked")) sticky.toTop();
  }),
};

const sticky = stickyHero({
  hero: $("hero"),
  below: [$("views"), $("pantry-view"), $("recipes-view"), $("plan-view")],
  boundaryEl: $("views"),
  thresholdFraction: UNSTICK_FRACTION,
});

let autoplay = null;
whenIdle(IDLE_MS, {
  start: () => {
    closeContext();
    closeWarningsPanel();
    closeExpanded();
    sticky.toTop();
    autoplay = setInterval(advance, AUTO_STEP_MS);
  },
  stop: () => clearInterval(autoplay),
});
renderAdd($("add"), actions);
renderSwitcher($("views"), { pantry: $("pantry-view"), recipes: $("recipes-view"), plan: $("plan-view") });
async function followChanges() {
  let token = null;
  for (;;) {
    try {
      const next = (await api.changes(token)).token;
      if (token && next !== token) await Promise.all([load(), refreshExpanded(), refreshFood()]);
      token = next;
    } catch {
      await new Promise((resolve) => setTimeout(resolve, RETRY_MS));
    }
  }
}

load().catch(showError);
followChanges();
setInterval(() => load().catch(showError), REFRESH_MS);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) load().catch(showError);
});
