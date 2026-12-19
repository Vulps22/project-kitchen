import { h } from "../dom.js";

export function segmented(options, selected, onSelect) {
  return h(
    "div",
    { class: "segmented", role: "tablist" },
    options.map(({ key, label }) =>
      h(
        "button",
        {
          class: "segment",
          type: "button",
          role: "tab",
          "aria-selected": String(key === selected),
          disabled: key === selected,
          onclick: () => onSelect(key),
        },
        label,
      ),
    ),
  );
}
