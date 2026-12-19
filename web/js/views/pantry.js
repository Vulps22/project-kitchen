import { h, fill } from "../dom.js";
import { icon } from "../icons.js";
import { ingredientCard } from "./ingredient-card.js";

let query = "";

export function renderPantry(target, cards, actions) {
  const grid = h("ul", { class: "tile-grid" });
  const empty = h("p", { class: "empty", hidden: true }, "Nothing called that in the house.");
  const tiles = cards.map((card) => ({ name: card.name.toLowerCase(), el: ingredientCard(card, actions) }));
  grid.append(...tiles.map((t) => t.el));

  const filter = () => {
    const q = query.trim().toLowerCase();
    let shown = 0;
    for (const t of tiles) {
      const match = !q || t.name.includes(q);
      t.el.hidden = !match;
      if (match) shown += 1;
    }
    empty.hidden = shown > 0;
  };

  const input = h("input", {
    class: "search-input",
    type: "search",
    placeholder: "Search the pantry",
    "aria-label": "Search the pantry",
    value: query,
    oninput: (e) => { query = e.target.value; filter(); },
  });

  fill(target, h("label", { class: "search" }, icon("search"), input), grid, empty);
  filter();
}
