import { h, fill } from "../dom.js";
import { icon } from "../icons.js";
import { actionRow } from "../cards/context.js";
import { TONES } from "./recipe-card.js";

const NUTRIENTS = [
  ["energy_kcal", "Energy (kcal)"],
  ["energy_kj", "Energy (kJ)"],
  ["fat_g", "Fat (g)"],
  ["sat_fat_g", "Saturates (g)"],
  ["carbs_g", "Carbohydrate (g)"],
  ["sugars_g", "Sugars (g)"],
  ["fibre_g", "Fibre (g)"],
  ["protein_g", "Protein (g)"],
  ["salt_g", "Salt (g)"],
  ["serving_g", "Serving (g)"],
];
const PATH = /(recipe\.(\w+)|(ingredients|nutrition)\[(\d+)\](?:\.amounts\[(\d+)\])?)/g;
const LIST_ID = "ingredient-names";

const people = (n) => `${n} ${n === 1 ? "person" : "people"}`;
const listed = (items) => (items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items.at(-1)}`);

function toNumber(text) {
  const clean = text.trim().replace(",", ".").replace("½", ".5").replace("¼", ".25").replace("¾", ".75");
  if (!clean) return null;
  const value = Number(clean.startsWith(".") ? `0${clean}` : clean);
  return Number.isFinite(value) ? value : undefined;
}

function fitHeight(el) {
  el.style.height = "auto";
  el.style.height = `${el.scrollHeight}px`;
}

function textField(value, onInput, { placeholder = "", cls = "", label, list, wrap = false } = {}) {
  if (wrap) {
    const area = h("textarea", {
      class: `edit edit-wrap ${cls}`,
      rows: 1,
      placeholder,
      "aria-label": label,
      enterkeyhint: "done",
      oninput: (e) => { fitHeight(e.target); onInput(e.target.value.trim() || null, e.target); },
      onkeydown: (e) => { if (e.key === "Enter") { e.preventDefault(); e.target.blur(); } },
    });
    area.value = value ?? "";
    return area;
  }
  return h("input", {
    class: `edit ${cls}`,
    type: "text",
    value: value ?? "",
    placeholder,
    "aria-label": label,
    list,
    enterkeyhint: "done",
    oninput: (e) => onInput(e.target.value.trim() || null, e.target),
    onkeydown: (e) => e.key === "Enter" && e.target.blur(),
  });
}

function numberField(value, onInput, opts) {
  return textField(value == null ? "" : String(value), (text, el) => {
    const number = toNumber(text ?? "");
    el.classList.toggle("edit-bad", number === undefined);
    if (number !== undefined) onInput(number);
  }, { ...opts, cls: `edit-number ${opts.cls ?? ""}` });
}

function unsureMarks(draft) {
  const marks = new WeakSet();
  const fields = new Set();
  for (const { where } of draft.unsure ?? []) {
    for (const m of where.matchAll(PATH)) {
      if (m[2]) fields.add(m[2]);
      const item = m[3] && draft[m[3]]?.[Number(m[4])];
      if (!item) continue;
      const amount = m[5] != null ? item.amounts?.[Number(m[5])] : null;
      marks.add(amount ?? item);
    }
  }
  return { marks, fields };
}

export function confirmPage(target, { draft, names, recipes, photoUrl }, { onConfirm }) {
  const byId = new Map(names.map((n) => [n.id, n.name]));
  const byName = new Map(names.map((n) => [n.name.toLowerCase(), n.id]));
  const { marks, fields } = unsureMarks(draft);
  let keepImage = draft.image === "found";

  const sizes = () =>
    [...new Set([...draft.ingredients.flatMap((i) => i.amounts.map((a) => a.serves)), ...draft.nutrition.map((n) => n.serves)])]
      .sort((a, b) => a - b);
  const nameOf = (item) => ("id" in item.ingredient ? byId.get(item.ingredient.id) : item.ingredient.new) ?? "";
  const flag = (thing) => (marks.has(thing) ? " unsure" : "");

  function render() {
    const scroller = target.closest(".sheet");
    const top = scroller?.scrollTop ?? 0;
    fill(target, page());
    target.querySelectorAll(".edit-wrap").forEach(fitHeight);
    if (scroller) scroller.scrollTop = top;
  }

  function removeIngredient(index) {
    draft.ingredients.splice(index, 1);
    const shift = (pos) => (pos == null || pos === index ? null : pos > index ? pos - 1 : pos);
    for (const item of draft.ingredients) item.alternative_to = shift(item.alternative_to);
    for (const n of draft.nutrition) n.swap = shift(n.swap);
    render();
  }

  function addIngredient() {
    draft.ingredients.push({ ingredient: { new: "" }, alternative_to: null, pantry: false, notes: null, amounts: [] });
    render();
    target.querySelector(".confirm-ingredient:last-of-type .edit-name")?.focus();
  }

  function image() {
    const shown = keepImage && photoUrl;
    return h(
      "div",
      { class: `expanded-image confirm-image tone-${(draft.existing_recipe_id ?? 0) % TONES}${shown ? " has-photo" : ""}`,
        style: shown ? `background-image: url("${photoUrl}")` : null },
      !shown && h("p", { class: "confirm-image-none" }, photoUrl ? "Photo dropped" : "No dish photo found"),
      photoUrl && h("button", {
        class: "round round-small confirm-image-toggle",
        type: "button",
        "aria-label": keepImage ? "Drop this photo" : "Keep the photo",
        onclick: () => { keepImage = !keepImage; render(); },
      }, icon(keepImage ? "image-off" : "image")),
    );
  }

  function recipeChoice() {
    return h(
      "select",
      { class: "confirm-target", "aria-label": "New or existing recipe",
        onchange: (e) => { draft.existing_recipe_id = e.target.value ? Number(e.target.value) : null; render(); } },
      h("option", { value: "" }, "New recipe"),
      [...recipes].sort((a, b) => a.name.localeCompare(b.name)).map((r) =>
        h("option", { value: String(r.id), selected: r.id === draft.existing_recipe_id }, `Updates ${r.name}`)),
    );
  }

  function head() {
    const r = draft.recipe;
    const edit = (key, label, placeholder, wrap = false) =>
      textField(r[key], (v) => { r[key] = v; }, { label, placeholder, wrap, cls: `edit-${key}${fields.has(key) ? " unsure" : ""}` });
    const shown = sizes();
    return h(
      "div",
      { class: "expanded-head" },
      recipeChoice(),
      edit("name", "Recipe name", "Recipe name", true),
      h("p", { class: "meta confirm-meta" }, edit("source", "Source", "Source"), " · ", edit("card_code", "Card code", "Card code")),
      h("p", { class: "confirm-sizes" }, shown.length
        ? `${draft.existing_recipe_id == null ? "Amounts" : "Adds or replaces amounts"} for ${listed(shown.map(String))} ${shown.at(-1) === 1 ? "person" : "people"}`
        : "No amounts printed"),
    );
  }

  function doubts() {
    if (!draft.unsure?.length) return null;
    return h("ul", { class: "confirm-doubts" }, draft.unsure.map((u) => h("li", {}, u.why)));
  }

  function amountBox(item, serves) {
    const find = () => item.amounts.find((a) => a.serves === serves);
    const ensure = () => find() ?? item.amounts[item.amounts.push({ serves, printed: null, count: null, size: null, unit: null, notes: null }) - 1];
    const tidy = () => {
      const a = find();
      if (a && !a.printed && a.count == null && a.size == null && !a.unit) item.amounts.splice(item.amounts.indexOf(a), 1);
    };
    const set = (key) => (value) => { ensure()[key] = value; tidy(); };
    const a = find();
    return h(
      "div",
      { class: `confirm-amount${a ? flag(a) : " confirm-amount-empty"}` },
      h("span", { class: "confirm-amount-size" }, people(serves)),
      textField(a?.printed, set("printed"), { label: `Amount for ${people(serves)}`, placeholder: "none", cls: "edit-printed" }),
      h("span", { class: "confirm-amount-parts" },
        numberField(a?.count, set("count"), { label: "Count", placeholder: "count" }),
        "×",
        numberField(a?.size, set("size"), { label: "Size", placeholder: "size" }),
        textField(a?.unit, set("unit"), { label: "Unit", placeholder: "unit", cls: "edit-unit" }),
      ),
    );
  }

  function swapChoice(item, index) {
    const options = draft.ingredients
      .map((other, n) => ({ other, n }))
      .filter(({ other, n }) => n !== index && other.alternative_to == null);
    const taken = draft.ingredients.some((other) => other.alternative_to === index);
    if (taken || !options.length) return null;
    return h(
      "select",
      { class: "confirm-swap", "aria-label": "Swap for",
        onchange: (e) => { item.alternative_to = e.target.value === "" ? null : Number(e.target.value); render(); } },
      h("option", { value: "" }, "Not a swap"),
      options.map(({ other, n }) =>
        h("option", { value: String(n), selected: item.alternative_to === n }, `Swap for ${nameOf(other) || "unnamed"}`)),
    );
  }

  function ingredient(item, index) {
    const isNew = () => !("id" in item.ingredient);
    const badge = h("span", { class: "chip chip-new", hidden: !isNew() }, "new");
    const name = textField(nameOf(item), (value, el) => {
      const id = value && byName.get(value.toLowerCase());
      item.ingredient = id ? { id } : { new: (value ?? "").toLowerCase() };
      badge.hidden = !isNew();
      el.classList.toggle("edit-bad", !value);
    }, { label: "Ingredient", placeholder: "ingredient", cls: "edit-name", list: LIST_ID });
    return h(
      "li",
      { class: `confirm-ingredient${item.alternative_to != null ? " confirm-alternative" : ""}${flag(item)}` },
      h("div", { class: "confirm-ingredient-head" },
        name,
        badge,
        h("button", {
          class: `chip chip-toggle${item.pantry ? " chip-on" : ""}`,
          type: "button",
          "aria-pressed": String(item.pantry),
          onclick: () => { item.pantry = !item.pantry; render(); },
        }, "pantry"),
        h("button", { class: "round round-small", type: "button", "aria-label": "Remove ingredient", onclick: () => removeIngredient(index) }, icon("trash-2")),
      ),
      h("div", { class: "confirm-ingredient-extra" },
        textField(item.notes, (v) => { item.notes = v; }, { label: "Note", placeholder: "note", cls: "edit-note" }),
        swapChoice(item, index),
      ),
      h("div", { class: "confirm-amounts" }, sizes().map((serves) => amountBox(item, serves))),
    );
  }

  function nutrition() {
    if (!draft.nutrition.length) return null;
    const heading = (n) => {
      const swap = n.swap != null && draft.ingredients[n.swap];
      return `${people(n.serves)}${swap ? `, with ${nameOf(swap)}` : n.variant !== "standard" ? `, ${n.variant}` : ""}`;
    };
    return [
      h("h3", { class: "expanded-section" }, "Nutrition per person"),
      h("div", { class: "confirm-table-wrap" }, h(
        "table",
        { class: "confirm-nutrition" },
        h("thead", {}, h("tr", {}, h("th", {}), draft.nutrition.map((n) => h("th", { class: flag(n).trim() }, heading(n))))),
        h("tbody", {}, NUTRIENTS.map(([key, label]) =>
          h("tr", {}, h("th", {}, label), draft.nutrition.map((n) =>
            h("td", {}, numberField(n[key], (v) => { n[key] = v; }, { label: `${label}, ${heading(n)}`, placeholder: "—" })))))),
      )),
    ];
  }

  function page() {
    return [
      image(),
      head(),
      actionRow([{ icon: "check", label: "Save recipe", primary: true, run: () => onConfirm(draft, keepImage && Boolean(photoUrl)) }]),
      doubts(),
      h("h3", { class: "expanded-section" }, "Ingredients"),
      h("ul", { class: "confirm-ingredients" }, draft.ingredients.map(ingredient)),
      h("div", { class: "confirm-add" },
        h("button", { class: "round", type: "button", "aria-label": "Add an ingredient", onclick: addIngredient }, icon("plus"))),
      ...(nutrition() ?? []),
      h("datalist", { id: LIST_ID }, names.map((n) => h("option", { value: n.name }))),
    ];
  }

  render();
}
