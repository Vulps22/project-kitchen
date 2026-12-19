import { keepAwake } from "./awake.js";
import { enterFullscreen, isFullscreen, onFullscreenChange } from "./fullscreen.js";

const CHECK_MS = 3_000;
const REMEMBER = "kitchen.keepAwake";

const frame = document.getElementById("app");
const expand = document.getElementById("expand");
const wake = keepAwake();
let firstTouch = true;

expand.addEventListener("click", () => {
  localStorage.setItem(REMEMBER, "on");
  firstTouch = false;
  wake();
  enterFullscreen();
});

const onTouch = () => {
  if (localStorage.getItem(REMEMBER) !== "on") return;
  wake();
  if (firstTouch) enterFullscreen();
  firstTouch = false;
};
document.addEventListener("pointerdown", onTouch);
if (localStorage.getItem(REMEMBER) === "on") wake();

const overlayOpen = () => frame.contentDocument?.documentElement.classList.contains("page-locked") ?? false;
const showExpand = () => { expand.hidden = isFullscreen() || overlayOpen(); };
const watchOverlays = new MutationObserver(showExpand);
const watchFrame = () => {
  frame.contentDocument.addEventListener("pointerdown", onTouch);
  watchOverlays.disconnect();
  watchOverlays.observe(frame.contentDocument.documentElement, { attributes: true, attributeFilter: ["class"] });
  showExpand();
};
frame.addEventListener("load", watchFrame);
if (frame.contentDocument?.readyState === "complete" && frame.contentDocument.URL !== "about:blank") watchFrame();
onFullscreenChange(showExpand);
showExpand();

async function fetchVersion() {
  const res = await fetch("api/version", { cache: "no-store" });
  return res.ok ? res.text() : null;
}

let known = await fetchVersion().catch(() => null);
setInterval(async () => {
  const version = await fetchVersion().catch(() => null);
  if (!version) return;
  if (known && version !== known) frame.contentWindow.location.reload();
  known = version;
}, CHECK_MS);
