export function keepAwake() {
  const audio = new Audio("silence.wav");
  audio.loop = true;
  let wanted = false;
  let lock = null;

  const start = () => {
    wanted = true;
    if (audio.paused) audio.play().catch(() => {});
    if (navigator.wakeLock && (!lock || lock.released)) {
      navigator.wakeLock.request("screen").then((l) => { lock = l; }).catch(() => {});
    }
  };

  document.addEventListener("visibilitychange", () => {
    if (wanted && !document.hidden) start();
  });
  return start;
}
