import { h } from "../dom.js";

export function toNumber(text) {
  const clean = text.trim().replace(",", ".").replace("½", ".5").replace("¼", ".25").replace("¾", ".75");
  if (!clean) return null;
  const value = Number(clean.startsWith(".") ? `0${clean}` : clean);
  return Number.isFinite(value) ? value : undefined;
}

export function fitHeight(el) {
  el.style.height = "auto";
  el.style.height = `${el.scrollHeight}px`;
}

export function textField(value, onInput, { placeholder = "", cls = "", label, list, wrap = false } = {}) {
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

export function numberField(value, onInput, opts) {
  return textField(value == null ? "" : String(value), (text, el) => {
    const number = toNumber(text ?? "");
    el.classList.toggle("edit-bad", number === undefined);
    if (number !== undefined) onInput(number);
  }, { ...opts, cls: `edit-number ${opts.cls ?? ""}` });
}
