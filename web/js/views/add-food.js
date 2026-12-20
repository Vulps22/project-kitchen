import { h, fill } from "../dom.js";
import { icon } from "../icons.js";
import { actionRow, openScreenContext } from "../cards/context.js";
import { openSheet } from "../cards/sheet.js";
import { openMic } from "../mic.js";
import { pickPhotos } from "../pick.js";
import { fitHeight, numberField, textField } from "./fields.js";
import { TONES } from "./recipe-card.js";

const SAVE_MS = 400;
const LIST_ID = "food-names";
const PLACES = [["fridge", "Fridge"], ["cupboard", "Cupboard"]];

let current = null;

export function refreshFood() {
  return current?.refresh();
}

function socketUrl() {
  const url = new URL("api/food/listen", location.href);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  return url;
}

export function addFood(button, actions) {
  if (current) return;
  const api = actions.api;
  let state = { listening: false, lines: [] };
  let names = new Set();
  let socket = null;
  let mic = null;
  let heard = "";
  let phase = "idle";
  const pending = new Map();
  const shown = new Map();

  const controls = h("div", { class: "food-controls" });
  const list = h("ol", { class: "food-list" });
  let editing = false;
  const heardEl = h("textarea", {
    class: "food-heard",
    rows: 1,
    "aria-label": "What was heard",
    enterkeyhint: "done",
    onfocus: () => {
      editing = true;
      if (phase === "listening" && socket?.readyState === WebSocket.OPEN) socket.send("hold");
    },
    oninput: (e) => fitHeight(e.target),
    onkeydown: (e) => {
      if (e.key !== "Enter") return;
      e.preventDefault();
      e.target.blur();
    },
    onblur: (e) => {
      editing = false;
      correctHeard(e.target.value);
    },
  });
  const datalist = h("datalist", { id: LIST_ID });
  const fail = (err) => actions.toast(err.message, "error");

  const sheet = openSheet(button, { label: "Add food", onClose: close });
  sheet.body.classList.add("sheet-body-narrow");
  fill(sheet.body, h("h2", { class: "sheet-title" }, "Add food"), controls, list, heardEl, datalist);

  function send(rowId) {
    const entry = pending.get(rowId);
    if (!entry) return Promise.resolve();
    pending.delete(rowId);
    clearTimeout(entry.timer);
    return api.editFoodRow(rowId, entry.changes).catch(fail);
  }

  function queue(rowId, key, value, now = false) {
    const entry = pending.get(rowId) ?? { changes: {}, timer: null };
    entry.changes[key] = value;
    clearTimeout(entry.timer);
    pending.set(rowId, entry);
    if (now) send(rowId);
    else entry.timer = setTimeout(() => send(rowId), SAVE_MS);
  }

  const flush = () => Promise.all([...pending.keys()].map(send));

  function choosePhoto(rowId) {
    const upload = (files) => files[0] && api.foodImage(rowId, files[0]).then(refresh).catch(fail);
    openScreenContext([
      { icon: "camera", label: "Take a photo", primary: true, run: () => pickPhotos(upload, { camera: true }) },
      { icon: "images", label: "Choose a photo", run: () => pickPhotos(upload, { camera: false }) },
    ]);
  }

  function rowEl(row) {
    const doubts = new Set(row.unsure.map((u) => u.field));
    const mark = (field) => (doubts.has(field) ? " unsure" : "");
    const badge = h("span", { class: "chip chip-new", hidden: !row.new }, "new");
    return h(
      "li",
      { class: "food-row" },
      h("button", {
        class: `food-image tone-${row.id % TONES}${row.image ? " has-photo" : ""}`,
        type: "button",
        style: row.image ? `background-image: url("${row.image}")` : null,
        "aria-label": "Photo of this food",
        onclick: () => choosePhoto(row.id),
      }, !row.image && icon("camera")),
      h("div", { class: "food-name" },
        textField(row.name, (value, el) => {
          el.classList.toggle("edit-bad", !value);
          badge.hidden = !value || names.has(value.toLowerCase());
          queue(row.id, "name", value ?? "");
        }, { label: "Food", placeholder: "food", cls: `food-name-edit${mark("ingredient")}`, list: LIST_ID }),
        badge),
      numberField(row.count, (v) => queue(row.id, "count", v), { label: "Quantity", placeholder: "qty", cls: `food-count${mark("count")}` }),
      numberField(row.size, (v) => queue(row.id, "size", v), { label: "Size or weight", placeholder: "size", cls: `food-size${mark("size")}` }),
      textField(row.unit, (v) => queue(row.id, "unit", v), { label: "Unit", placeholder: "unit", cls: `food-unit${mark("unit")}` }),
      h("input", {
        class: `edit food-date${mark("expires")}`,
        type: "date",
        value: row.expires ?? "",
        "aria-label": "Use by",
        onchange: (e) => queue(row.id, "expires", e.target.value || null, true),
      }),
      h("select", {
        class: `food-place${mark("place")}`,
        "aria-label": "Fridge or cupboard",
        onchange: (e) => queue(row.id, "place", e.target.value, true),
      }, PLACES.map(([value, label]) => h("option", { value, selected: row.place === value }, label))),
      textField(row.notes, (v) => queue(row.id, "notes", v), { label: "Note", placeholder: "note", cls: `food-note${mark("notes")}` }),
      h("button", {
        class: "round round-small food-remove",
        type: "button",
        "aria-label": "Remove",
        onclick: () => api.removeFoodRow(row.id).then(refresh).catch(fail),
      }, icon("trash-2")),
      row.unsure.length > 0 && h("p", { class: "food-doubts" }, row.unsure.map((u) => u.why).join(" ")),
    );
  }

  function lineEl(line) {
    const remove = h("button", {
      class: "round round-small food-remove",
      type: "button",
      "aria-label": "Remove",
      onclick: () => api.removeFoodLine(line.id).then(refresh).catch(fail),
    }, icon("trash-2"));
    if (line.status === "reading") {
      return h("li", { class: "food-row food-line" },
        h("span", { class: "food-spinner", "aria-hidden": "true" }),
        h("p", { class: "food-said" }, line.said),
        remove);
    }
    const retry = line.status === "failed" && h("button", {
      class: "round round-small",
      type: "button",
      "aria-label": "Try again",
      onclick: () => api.retryFoodLine(line.id).then(refresh).catch(fail),
    }, icon("rotate-ccw"));
    return h("li", { class: "food-row food-line food-line-stuck" },
      h("p", { class: "food-said" }, line.said),
      h("p", { class: "food-why" }, line.status === "failed" ? `Couldn't read this: ${line.error}` : line.error ?? "Nothing to add here"),
      retry,
      remove);
  }

  function renderList() {
    const wanted = [];
    for (const line of state.lines) {
      const items = line.status === "ready" && line.rows.length
        ? line.rows.map((row) => [`row-${row.id}`, row, rowEl])
        : [[`line-${line.id}`, line, lineEl]];
      for (const [key, data, build] of items) {
        const json = JSON.stringify(data);
        const old = shown.get(key);
        const keep = old && (old.json === json || old.el.contains(document.activeElement) || pending.has(data.id));
        const el = keep ? old.el : build(data);
        if (old && !keep) old.el.replaceWith(el);
        shown.set(key, { el, json: keep ? old.json : json });
        wanted.push([key, el]);
      }
    }
    const keys = new Set(wanted.map(([key]) => key));
    for (const [key, { el }] of shown) {
      if (!keys.has(key)) {
        el.remove();
        shown.delete(key);
      }
    }
    wanted.forEach(([, el], n) => {
      if (list.children[n] !== el) list.insertBefore(el, list.children[n] ?? null);
    });
  }

  function correctHeard(text) {
    if (phase !== "listening" || socket?.readyState !== WebSocket.OPEN) return;
    heard = text;
    socket.send(`replace:${text}`);
  }

  function renderHeard() {
    heardEl.placeholder = {
      starting: "Getting the microphone ready",
      listening: "Listening. Say what you have, then \u201cnext\u201d.",
      stopping: "Finishing",
      idle: state.listening ? "Listening on another screen" : "Tap the microphone and say what you have, with \u201cnext\u201d after each one.",
    }[phase];
    heardEl.readOnly = phase !== "listening";
    if (!editing) heardEl.value = phase === "listening" || phase === "stopping" ? heard : "";
    heardEl.classList.toggle("food-heard-live", Boolean(heardEl.value));
    fitHeight(heardEl);
  }

  function renderControls() {
    const rows = state.lines.some((l) => l.rows.length);
    const reading = state.lines.some((l) => l.status === "reading");
    const live = phase === "listening" || phase === "starting";
    fill(controls, actionRow([
      live
        ? { icon: "mic-off", label: "Stop listening", on: true, run: stop }
        : { icon: "mic", label: "Start listening", primary: !rows, run: start },
      state.lines.length > 0 && { icon: "trash-2", label: "Throw this list away", run: discard },
      rows && { icon: "check", label: reading ? "Still reading" : "Add to the pantry", primary: !reading && !live, run: save },
    ].filter(Boolean)));
  }

  function render() {
    renderControls();
    renderList();
    renderHeard();
  }

  async function refresh() {
    if (current !== view) return;
    try {
      const [fresh, known] = await Promise.all([api.food(), api.ingredientNames()]);
      state = fresh;
      names = new Set(known.map((n) => n.name.toLowerCase()));
      fill(datalist, known.map((n) => h("option", { value: n.name })));
      render();
    } catch (err) {
      fail(err);
    }
  }

  function closeMic() {
    mic?.close();
    mic = null;
  }

  async function start() {
    if (socket) return;
    phase = "starting";
    heard = "";
    render();
    const ws = new WebSocket(socketUrl());
    ws.binaryType = "arraybuffer";
    socket = ws;
    ws.onmessage = (e) => {
      const message = JSON.parse(e.data);
      if (message.ready && phase === "starting") phase = "listening";
      if ("heard" in message) heard = message.heard;
      if (message.line) {
        mic?.beep();
        refresh();
      }
      if (message.error) actions.toast(message.error, "error");
      renderHeard();
      renderControls();
    };
    ws.onclose = () => {
      if (socket !== ws) return;
      socket = null;
      closeMic();
      phase = "idle";
      heard = "";
      render();
    };
    try {
      mic = await openMic((chunk) => ws.readyState === WebSocket.OPEN && ws.send(chunk));
      if (socket !== ws) closeMic();
    } catch (err) {
      fail(err);
      ws.close();
    }
  }

  function stop() {
    closeMic();
    if (socket?.readyState === WebSocket.OPEN) {
      phase = "stopping";
      socket.send("stop");
    } else {
      socket?.close();
    }
    render();
  }

  async function discard() {
    pending.forEach((entry) => clearTimeout(entry.timer));
    pending.clear();
    await api.discardFood().catch(fail);
    await refresh();
  }

  async function save() {
    await flush();
    try {
      const { added } = await api.confirmFood();
      actions.toast(`Added ${added} to the pantry`, "info");
      close();
    } catch (err) {
      fail(err);
    }
  }

  function close() {
    if (current !== view) return;
    current = null;
    flush();
    closeMic();
    const ws = socket;
    socket = null;
    ws?.close();
    sheet.close();
  }

  const view = { refresh };
  current = view;
  render();
  refresh();
}
