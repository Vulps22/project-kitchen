import { h, fill } from "../dom.js";
import { icon } from "../icons.js";
import { onHold } from "../cards/hold.js";
import { openContext } from "../cards/context.js";
import { openSheet } from "../cards/sheet.js";
import { TONES, meta, openRecipe, photo, planActions, recipeActions } from "./recipe-card.js";
import { byName, readiness, searchText } from "./recipes.js";
import { searchView } from "./search.js";

const DAY_MS = 86_400_000;
const weekday = new Intl.DateTimeFormat("en-GB", { weekday: "long" });

const parse = (iso) => {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
};
const between = (from, to) => Math.round((parse(to) - parse(from)) / DAY_MS);
const weekOf = (iso) => {
  const date = parse(iso);
  date.setDate(date.getDate() - date.getDay());
  return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, "0"), String(date.getDate()).padStart(2, "0")].join("-");
};

function dayWord(iso, today) {
  const n = between(today, iso);
  if (n === 0) return "Tonight";
  if (n === -1) return "Yesterday";
  if (n === 1) return "Tomorrow";
  if (n > 1 && n < 7) return weekday.format(parse(iso));
  if (n >= 7) return `Next ${weekday.format(parse(iso))}`;
  return `${-n} days ago`;
}

function weekWord(start, today) {
  const n = between(weekOf(today), start) / 7;
  if (n === 0) return "This week";
  if (n === 1) return "Next week";
  return n < 0 ? "Last week" : `In ${n} weeks`;
}

function stateLine(day) {
  if (day.state === "eaten") return h("p", { class: "recipe-ready" }, "Eaten");
  if (day.state === "skipped") return h("p", { class: "plan-quiet" }, "Skipped");
  if (day.source === "picked") return h("p", { class: "plan-quiet" }, "Your pick");
  return day.why && h("p", { class: "plan-quiet" }, day.why);
}

function openPicker(anchor, day, label, recipes, actions) {
  const title = `Pick for ${/^(Tonight|Tomorrow)$/.test(label) ? label.toLowerCase() : label}`;
  const sheet = openSheet(anchor, { label: title, onClose: () => sheet.close() });
  const list = h("div");
  const entries = [...recipes].sort(byName).map((recipe) => {
    const el = h(
      "li",
      { class: `card recipe-tile${recipe.id === day.recipe_id ? " plan-done" : ""}` },
      photo("feature-image", recipe, recipe.id % TONES),
      h("h3", { class: "recipe-title" }, recipe.name),
      meta(recipe),
      readiness(recipe),
    );
    el.addEventListener("click", async () => {
      await sheet.close();
      actions.pickMeal(day.meal_id, recipe.id);
    });
    return { text: searchText(recipe), el };
  });
  fill(sheet.body, h("h2", { class: "sheet-title" }, title), list);
  searchView(list, { label: "Search recipes or ingredients", empty: "No recipe matches that." })(
    h("ul", { class: "recipe-grid" }, entries.map((e) => e.el)),
    entries,
  );
}

function dayTile(day, today, running, recipes, actions) {
  const recipe = day.recipe ?? { id: day.recipe_id, name: "Recipe gone" };
  const n = between(today, day.day);
  const tone = recipe.id % TONES;
  const label = dayWord(day.day, today);
  const pending = day.state === "planned" && day.meal_id != null;
  const open = pending && n >= 0;
  const el = h(
    "li",
    { class: `card recipe-tile${open ? "" : " plan-done"}` },
    photo("feature-image", recipe, tone),
    h("p", { class: `eyebrow${n === 0 && day.state !== "skipped" ? " eyebrow-plan" : ""}` }, label),
    h("h3", { class: "recipe-title" }, recipe.name),
    day.recipe && meta(recipe),
    stateLine(day),
    open && running?.days.includes(day.day) && h("span", { class: "plan-spinner", role: "status", "aria-label": "Re-planning" }),
  );
  if (!day.recipe) return el;
  const menu = n === 0 && day.state === "planned" ? recipeActions : planActions;
  el.addEventListener("click", async () => {
    openRecipe(el, await actions.recipe(recipe.id), { label, tone, menu }, actions);
  });
  if (open) {
    onHold(el, () => openContext(el, [
      { icon: "calendar-x", label: "Skip this day", run: () => actions.skipMeal(day.meal_id) },
      { icon: "shuffle", label: "Swap for something else", primary: true, run: () => actions.swapMeal(day.meal_id) },
      { icon: "list", label: "Pick a recipe", run: () => openPicker(el, day, label, recipes, actions) },
    ]));
  } else if (pending) {
    onHold(el, () => openContext(el, [
      { icon: "calendar-x", label: "I skipped this day", primary: true, run: () => actions.skipMeal(day.meal_id) },
    ]));
  }
  return el;
}

const ORDER_STATE = {
  open: ["On the list", "time-none"],
  bought: ["Bought", "time-calm"],
  stored: ["In the house", "time-calm-strong"],
  dropped: ["Taken off the list", "time-none"],
};

function orderTile(item) {
  const [text, tone] = ORDER_STATE[item.state];
  return h(
    "li",
    { class: `tile${item.state === "stored" || item.state === "dropped" ? " plan-done" : ""}` },
    photo("tile-image", item, item.ingredient_id % TONES),
    h("div", { class: "tile-body" },
      h("p", { class: "tile-name" }, item.name.charAt(0).toUpperCase() + item.name.slice(1)),
      item.amount && h("p", { class: "tile-qty" }, item.amount),
      h("p", { class: `ingredient-time ${tone}` }, text)),
  );
}

function status(plan) {
  if (plan.error && !plan.running) return h("p", { class: "plan-status time-off" }, `Planning didn't work: ${plan.error}`);
  return null;
}

function planButton(plan, actions) {
  const next = plan.target_week !== weekOf(plan.today);
  const label = `${plan.target_planned ? "Plan again" : "Plan"} ${next ? "next week" : "this week"}`;
  return h("button", {
    class: "round",
    type: "button",
    "aria-label": label,
    disabled: Boolean(plan.running),
    onclick: () => actions.planWeek(),
  }, plan.running?.mode === "full" ? h("span", { class: "plan-spinner", role: "status", "aria-label": "Planning" }) : icon("calendar-sync"));
}

export function renderPlan(target, plan, recipes, actions) {
  const weeks = new Map();
  for (const day of plan.days) {
    const start = weekOf(day.day);
    if (!weeks.has(start)) weeks.set(start, { days: [], order: [] });
    weeks.get(start).days.push(day);
  }
  for (const item of plan.order) {
    if (!weeks.has(item.week_start)) weeks.set(item.week_start, { days: [], order: [] });
    weeks.get(item.week_start).order.push(item);
  }
  const sections = [...weeks.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([start, week]) => h(
    "section",
    { class: "plan-week" },
    h("h2", { class: "plan-heading" }, weekWord(start, plan.today)),
    plan.summaries[start] && h("p", { class: "plan-summary" }, plan.summaries[start]),
    week.days.length > 0 && h("ul", { class: "recipe-grid" }, week.days.map((d) => dayTile(d, plan.today, plan.running, recipes, actions))),
    week.order.length > 0 && h("h3", { class: "plan-subheading" }, "Shopping"),
    week.order.length > 0 && h("ul", { class: "tile-grid" }, week.order.map(orderTile)),
  ));
  fill(
    target,
    h("div", { class: "plan-head" }, status(plan) ?? h("span"), planButton(plan, actions)),
    sections.length ? sections : h("p", { class: "empty" }, "No plan yet."),
  );
}
