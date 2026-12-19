import { keepAwake } from "./awake.js";
import { enterFullscreen } from "./fullscreen.js";

const CHECK_MS = 3_000;

const frame = document.getElementById("app");
const wake = keepAwake();
const onTap = () => {
  wake();
  enterFullscreen();
};

document.addEventListener("pointerdown", onTap);
frame.addEventListener("load", () => {
  frame.contentDocument?.addEventListener("pointerdown", onTap);
});

async function fetchVersion() {
  const res = await fetch("/api/version", { cache: "no-store" });
  return res.ok ? res.text() : null;
}

let known = await fetchVersion().catch(() => null);
setInterval(async () => {
  const version = await fetchVersion().catch(() => null);
  if (!version) return;
  if (known && version !== known) frame.contentWindow.location.reload();
  known = version;
}, CHECK_MS);
