import { h, fill } from "../dom.js";
import { icon } from "../icons.js";

const views = new WeakMap();

function create(target, { label, empty: emptyText }) {
  let query = "";
  let entries = [];
  const list = h("div", { class: "search-results" });
  const empty = h("p", { class: "empty", hidden: true }, emptyText);

  const filter = () => {
    const q = query.trim().toLowerCase();
    let shown = 0;
    for (const entry of entries) {
      const match = !q || entry.text.includes(q);
      entry.el.hidden = !match;
      if (match) shown += 1;
    }
    empty.hidden = shown > 0;
  };

  const input = h("input", {
    class: "search-input",
    type: "search",
    placeholder: label,
    "aria-label": label,
    oninput: (e) => { query = e.target.value; filter(); },
  });

  fill(target, h("label", { class: "search" }, icon("search"), input), list, empty);
  return (content, found) => {
    entries = found;
    fill(list, content);
    filter();
  };
}

export function searchView(target, options) {
  if (!views.has(target)) views.set(target, create(target, options));
  return views.get(target);
}
