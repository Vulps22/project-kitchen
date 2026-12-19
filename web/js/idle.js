const INTERACTIONS = ["pointerdown", "keydown", "wheel", "touchstart"];

export function whenIdle(ms, { start, stop }) {
  let timer = null;
  let running = false;
  const arm = () => {
    clearTimeout(timer);
    if (running) {
      running = false;
      stop();
    }
    timer = setTimeout(() => {
      running = true;
      start();
    }, ms);
  };
  for (const type of INTERACTIONS) document.addEventListener(type, arm, { capture: true, passive: true });
  arm();
}
