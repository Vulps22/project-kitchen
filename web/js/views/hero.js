import { h, fill } from "../dom.js";
import { relativeDay } from "../dates.js";
import { onHold } from "../cards/hold.js";
import { openContext } from "../cards/context.js";
import { TONES, meta, openRecipe, recipeActions } from "./recipe-card.js";

const VISIBLE_DEPTH = 2;
const DRAG_START_PX = 6;
const DRAG_UNIT = 0.6;
const SNAP_FRACTION = 0.3;
const FLICK_SPEED = 0.4;
const weekday = new Intl.DateTimeFormat("en-GB", { weekday: "long" });

let activeId = null;
let activeIndex = 0;
let step = () => {};

function dayName(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return weekday.format(new Date(y, m - 1, d));
}

function eyebrow(card, today) {
  switch (card.reason) {
    case "tonight": return ["Tonight", "eyebrow-plan"];
    case "this_week": return [`Planned for ${dayName(card.planned_day)}`, "eyebrow-plan"];
    case "liked":
    case "liked_mostly": return ["One you like", "eyebrow-liked"];
    default:
      if (card.planned_day === today) return ["Tonight", "eyebrow-plan"];
      if (card.planned_day) return [`Suggested for tonight · planned for ${dayName(card.planned_day)}`, ""];
      return ["Suggested for tonight", ""];
  }
}

function urgentLine(card) {
  const soonest = card.saves.length ? card.saves[0].days_left : card.soonest_days_left;
  if (soonest == null || soonest >= 7) return null;
  const items = card.stock
    .filter((s) => s.status === "ok" && s.days_left === soonest)
    .map((s) => s.item.toLowerCase());
  if (!items.length) return null;
  return h("p", { class: "feature-why" }, `Uses up ${items.join(", ")} (${relativeDay(soonest).toLowerCase()})`);
}

function front(card, { tone, label, labelTone }, children) {
  return [
    h("div", { class: `feature-image tone-${tone}`, "aria-hidden": "true" }),
    h("p", { class: `eyebrow ${labelTone}` }, label),
    h("h2", { class: "feature-title" }, card.name),
    meta(card),
    ...children,
  ];
}

function recipeCard(card, today, actions) {
  const [label, labelTone] = eyebrow(card, today);
  const tone = card.id % TONES;
  const el = h("li", { class: "card feature", "data-id": card.id }, front(card, { tone, label, labelTone }, [urgentLine(card)]));
  const isFront = () => el.classList.contains("feature-front");
  el.addEventListener("click", () => {
    if (isFront()) openRecipe(el, card, { label, tone }, actions);
  });
  onHold(el, () => {
    if (isFront()) openContext(el, recipeActions(card, actions));
  });
  return el;
}

function eatenCard(recipe, actions) {
  const el = h(
    "li",
    { class: "card feature", "data-id": "eaten" },
    front(recipe, { tone: recipe.id % TONES, label: "Eaten tonight", labelTone: "eyebrow-plan" }, []),
  );
  el.addEventListener("click", () => {
    if (el.classList.contains("feature-front")) openRecipe(el, recipe, { label: "Eaten tonight", tone: recipe.id % TONES, tickOff: true }, actions);
  });
  return el;
}

function stack(stage, cards, nav) {
  const found = cards.findIndex((c) => c.dataset.id === activeId);
  let index = found >= 0 ? found : Math.min(activeIndex, cards.length - 1);
  const count = cards.length;

  const around = (value) => {
    const half = count / 2;
    return ((((value + half) % count) + count) % count) - half;
  };

  const place = (position) => {
    cards.forEach((card, i) => {
      const offset = around(i - position);
      const depth = Math.abs(offset);
      card.style.setProperty("--offset", offset);
      card.style.setProperty("--depth", depth);
      card.style.zIndex = String(100 - Math.round(depth * 10));
      card.classList.toggle("feature-front", depth < 0.5);
      card.classList.toggle("feature-away", depth > VISIBLE_DEPTH + 0.5);
      card.setAttribute("aria-hidden", String(depth >= 0.5));
      card.querySelectorAll("button").forEach((b) => { b.tabIndex = depth < 0.5 ? 0 : -1; });
    });
  };

  const settle = () => {
    stage.classList.remove("stage-dragging");
    place(index);
    nav.counter.textContent = `${index + 1} of ${count}`;
    [...nav.dots.children].forEach((d, n) => d.classList.toggle("dot-on", n === index));
    activeId = cards[index].dataset.id;
    activeIndex = index;
  };

  const go = (to) => {
    index = ((to % count) + count) % count;
    settle();
  };
  step = (delta) => go(index + delta);

  cards.forEach((card, i) => {
    card.addEventListener("click", (e) => {
      if (i === index) return;
      e.preventDefault();
      e.stopPropagation();
      go(i);
    }, true);
  });

  let drag = null;
  let suppressClick = false;
  const unit = () => cards[index].offsetWidth * DRAG_UNIT;

  stage.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: 0, active: false, samples: [] };
  });

  stage.addEventListener("pointermove", (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    if (!drag.active) {
      if (Math.abs(dx) < DRAG_START_PX || Math.abs(dx) < Math.abs(dy)) return;
      drag.active = true;
      stage.setPointerCapture(e.pointerId);
      stage.classList.add("stage-dragging");
    }
    drag.moved = dx;
    drag.samples.push({ x: e.clientX, t: e.timeStamp });
    if (drag.samples.length > 5) drag.samples.shift();
    place(index - dx / unit());
  });

  const release = (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const { active, moved, samples } = drag;
    drag = null;
    if (!active) return;
    suppressClick = true;
    const first = samples[0];
    const last = samples.at(-1);
    const velocity = first && last && last.t > first.t ? (last.x - first.x) / (last.t - first.t) : 0;
    const progress = -moved / unit();
    let delta = Math.round(progress);
    if (delta === 0 && Math.abs(progress) > SNAP_FRACTION) delta = Math.sign(progress);
    if (delta === 0 && Math.abs(velocity) > FLICK_SPEED) delta = velocity < 0 ? 1 : -1;
    go(index + delta);
  };
  stage.addEventListener("pointerup", release);
  stage.addEventListener("pointercancel", release);

  stage.addEventListener("click", (e) => {
    if (!suppressClick) return;
    suppressClick = false;
    e.preventDefault();
    e.stopPropagation();
  }, true);

  let wheel = 0;
  stage.addEventListener("wheel", (e) => {
    if (Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return;
    e.preventDefault();
    wheel += e.deltaX;
    if (Math.abs(wheel) > 60) { go(index + Math.sign(wheel)); wheel = 0; }
  }, { passive: false });

  stage.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight") go(index + 1);
    if (e.key === "ArrowLeft") go(index - 1);
  });
  [...nav.dots.children].forEach((d, n) => d.addEventListener("click", () => go(n)));

  const fitHeight = () => {
    stage.style.removeProperty("--card-height");
    const tallest = Math.max(...cards.map((c) => c.offsetHeight));
    stage.style.setProperty("--card-height", `${tallest}px`);
    stage.style.height = `${tallest}px`;
  };
  let width = stage.clientWidth;
  new ResizeObserver(() => {
    if (stage.clientWidth === width) return;
    width = stage.clientWidth;
    fitHeight();
  }).observe(stage);
  fitHeight();
  settle();
}

export function advance() {
  step(1);
}

export function expandEaten() {
  document.querySelector('#hero [data-id="eaten"]')?.click();
}

export function showFirst() {
  activeId = null;
  activeIndex = 0;
}

export function showRecipe(id) {
  activeId = String(id);
}

export function renderHero(target, cards, today, actions) {
  const slides = [
    today.eaten && eatenCard(today.eaten, actions),
    ...cards.map((c) => recipeCard(c, today.date, actions)),
  ].filter(Boolean);

  const nav = {
    counter: h("p", { class: "hero-count" }),
    dots: h("div", { class: "dots", "aria-hidden": "true" }, slides.map(() => h("button", { class: "dot", type: "button", tabindex: "-1" }))),
  };
  const stage = h("ul", { class: "stage", tabindex: "0", "aria-label": "Recipe ideas" }, slides);

  fill(
    target,
    slides.length
      ? stage
      : h("p", { class: "empty" }, "Nothing to cook from what's in. Time for a shop."),
    slides.length > 1 && h("div", { class: "hero-foot" }, nav.dots, nav.counter),
  );
  if (slides.length) stack(stage, slides, nav);
}
