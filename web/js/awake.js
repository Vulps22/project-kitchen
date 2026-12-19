export function keepAwake() {
  const audio = new Audio("/silence.wav");
  audio.loop = true;
  let lock = null;

  const start = () => {
    if (audio.paused) audio.play().catch(() => {});
    if (navigator.wakeLock && (!lock || lock.released)) {
      navigator.wakeLock.request("screen").then((l) => { lock = l; }).catch(() => {});
    }
  };

  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) start();
  });
  return start;
}
