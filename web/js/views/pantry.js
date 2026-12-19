import { h } from "../dom.js";
import { ingredientCard } from "./ingredient-card.js";
import { searchView } from "./search.js";

export function renderPantry(target, cards, actions) {
  const show = searchView(target, { label: "Search the pantry", empty: "Nothing called that in the house." });
  const entries = cards.map((card) => ({ text: card.name.toLowerCase(), el: ingredientCard(card, actions) }));
  show(h("ul", { class: "tile-grid" }, entries.map((e) => e.el)), entries);
}
