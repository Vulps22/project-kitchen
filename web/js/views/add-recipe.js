import { h, fill } from "../dom.js";
import { icon } from "../icons.js";
import { actionRow } from "../cards/context.js";
import { openSheet } from "../cards/sheet.js";
import { confirmPage } from "./recipe-confirm.js";

const POLL_MS = 1000;

function pickPhotos(onPicked, { camera }) {
  const input = h("input", { type: "file", accept: "image/*", capture: camera && "environment", multiple: !camera, hidden: true });
  const done = () => {
    const files = [...input.files];
    input.remove();
    onPicked(files);
  };
  input.addEventListener("change", done);
  input.addEventListener("cancel", done);
  document.body.append(input);
  input.click();
}

export function addRecipe(button, actions) {
  let sheet = null;
  let files = [];
  let urls = [];
  let scanId = null;
  let timer = null;
  let ticker = null;
  let progress = null;

  const discard = () => {
    if (scanId) actions.api.discardScan(scanId).catch(() => {});
    scanId = null;
  };

  const close = () => {
    clearTimeout(timer);
    clearInterval(ticker);
    discard();
    urls.forEach(URL.revokeObjectURL);
    sheet?.close();
    sheet = null;
  };

  const add = (picked) => {
    files = [...files, ...picked];
    photos();
  };

  function photos() {
    urls.forEach(URL.revokeObjectURL);
    urls = files.map((f) => URL.createObjectURL(f));
    if (!sheet) {
      sheet = openSheet(button, { label: "New recipe", onClose: close });
      sheet.body.classList.add("sheet-body-narrow");
    }
    fill(
      sheet.body,
      h("h2", { class: "sheet-title" }, "New recipe"),
      h("ul", { class: "photo-grid" }, files.map((file, n) =>
        h("li", { class: "photo" },
          h("img", { src: urls[n], alt: `Photo ${n + 1}` }),
          h("button", {
            class: "round round-small photo-remove",
            type: "button",
            "aria-label": `Remove photo ${n + 1}`,
            onclick: () => {
              files = files.filter((f) => f !== file);
              photos();
            },
          }, icon("x"))))),
      actionRow([
        { icon: "camera", label: "Take a photo", run: () => pickPhotos(add, { camera: true }) },
        { icon: "images", label: "Choose photos or screenshots", run: () => pickPhotos(add, { camera: false }) },
        files.length && { icon: "check", label: "Read the recipe", primary: true, run: submit },
      ].filter(Boolean)),
    );
  }

  function processing() {
    const started = Date.now();
    const clock = h("p", { class: "processing-clock" }, "0:00");
    const lines = h("ol", { class: "processing-lines", "aria-live": "polite" });
    progress = { lines, shown: 0 };
    clearInterval(ticker);
    ticker = setInterval(() => {
      const seconds = Math.floor((Date.now() - started) / 1000);
      clock.textContent = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
    }, 1000);
    fill(sheet.body, h("div", { class: "processing" },
      h("span", { class: "processing-spinner", "aria-hidden": "true" }),
      h("p", { class: "processing-title", role: "status" }, "Processing new recipe"),
      clock,
      lines));
  }

  function showProgress(found) {
    if (!progress?.lines.isConnected) return;
    for (const line of found.slice(progress.shown)) {
      progress.lines.append(h("li", { class: `processing-line processing-${line.kind}` }, line.text));
    }
    progress.shown = found.length;
    progress.lines.lastElementChild?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }

  function failed(message) {
    clearInterval(ticker);
    fill(sheet.body, h("div", { class: "processing" },
      h("p", { class: "processing-title" }, "Couldn't read that recipe"),
      h("p", { class: "processing-error" }, message),
      actionRow([{ icon: "camera", label: "Back to the photos", primary: true, run: photos }])));
  }

  async function submit() {
    discard();
    processing();
    try {
      scanId = (await actions.api.startScan(files)).id;
      poll();
    } catch (err) {
      failed(err.message);
    }
  }

  async function poll() {
    if (!sheet || !scanId) return;
    try {
      const state = await actions.api.scan(scanId);
      showProgress(state.progress);
      if (state.status === "reading") {
        timer = setTimeout(poll, POLL_MS);
        return;
      }
      if (state.status === "failed") {
        scanId = null;
        failed(state.error);
        return;
      }
      clearInterval(ticker);
      const [names, recipes] = await Promise.all([actions.api.ingredientNames(), actions.api.recipes()]);
      if (!sheet) return;
      confirmPage(sheet.body, {
        draft: state.draft,
        names,
        recipes,
        photoUrl: state.draft.image === "found" ? `api/scans/${scanId}/image` : null,
      }, { onConfirm: save });
    } catch (err) {
      failed(err.message);
    }
  }

  async function save(draft, keepImage) {
    try {
      const saved = await actions.api.confirmScan(scanId, draft, keepImage);
      scanId = null;
      close();
      actions.added(saved, draft.recipe.name);
    } catch (err) {
      actions.toast(err.message, "error");
    }
  }

  photos();
}
