import { h } from "../dom.js";
import { icon } from "../icons.js";

let open = null;

function roundButton(action, { before, after }) {
  return h(
    "button",
    {
      class: ["round", action.primary && "round-primary", action.on && "round-on", action.end && "round-end"].filter(Boolean).join(" "),
      type: "button",
      "aria-label": action.label,
      "aria-pressed": action.on == null ? null : String(action.on),
      onclick: async (e) => {
        e.stopPropagation();
        const button = e.currentTarget;
        button.classList.remove("round-pop");
        void button.offsetWidth;
        button.classList.add("round-pop");
        before?.();
        await action.run();
        await after?.();
      },
    },
    icon(action.icon),
  );
}

export function actionRow(actions, hooks = {}) {
  return h("div", { class: "actions-row" }, actions.map((a) => roundButton(a, hooks)));
}

export function closeContext() {
  if (!open) return;
  const layer = open;
  open = null;
  layer.classList.remove("context-open");
  setTimeout(() => layer.remove(), 200);
}

function present(rect, radius, row) {
  const veil = h("div", { class: "context-veil" }, row);
  Object.assign(veil.style, {
    top: `${rect.top}px`,
    left: `${rect.left}px`,
    width: `${rect.width}px`,
    height: `${rect.height}px`,
    borderRadius: radius,
  });
  const layer = h("div", { class: "context-layer", onclick: closeContext }, veil);
  document.body.append(layer);
  const fit = () => {
    const scale = Math.min(1, (rect.width - 16) / row.scrollWidth, (rect.height - 16) / row.scrollHeight);
    veil.style.setProperty("--fit", scale);
  };
  new ResizeObserver(fit).observe(row);
  requestAnimationFrame(() => layer.classList.add("context-open"));
  open = layer;
}

const around = (anchor) => [anchor.getBoundingClientRect(), getComputedStyle(anchor).borderRadius];

export function openContext(anchor, actions) {
  closeContext();
  present(...around(anchor), actionRow(actions, { before: closeContext }));
}

export function openContextRow(anchor, row) {
  closeContext();
  present(...around(anchor), row);
}

export function openScreenContext(actions) {
  closeContext();
  present({ top: 0, left: 0, width: innerWidth, height: innerHeight }, "0", actionRow(actions, { before: closeContext }));
}
