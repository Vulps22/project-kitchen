const AXIS_PX = 8;
const RESIST = 0.25;
const WHEEL_RESET_MS = 400;
const FRICTION = 0.95;
const MIN_SPEED = 0.02;
const EDGE_PX = 2;
const OVERLAYS = ".expand-layer, .context-layer, .warnings-layer, .hazard";

export function stickyHero({ hero, below, boundaryEl, thresholdFraction }) {
  const threshold = () => innerHeight * thresholdFraction;
  const boundary = () => boundaryEl.getBoundingClientRect().top + scrollY;
  const atTop = () => scrollY <= EDGE_PX;
  const atBoundary = () => Math.abs(scrollY - boundary()) <= EDGE_PX;

  let touch = null;
  let passing = false;
  let lastY = scrollY;

  const pull = (els, px) => {
    for (const el of els) el.style.transform = px ? `translateY(${px}px)` : "";
  };

  const settle = (els) => {
    for (const el of els) {
      el.classList.add("pull-settling");
      el.addEventListener("transitionend", () => el.classList.remove("pull-settling"), { once: true });
    }
    pull(els, 0);
  };

  const toTop = () => {
    passing = true;
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const glide = (speed) => {
    let last = performance.now();
    const frame = (now) => {
      const dt = now - last;
      last = now;
      speed *= FRICTION ** (dt / 16);
      if (Math.abs(speed) < MIN_SPEED || touch) return;
      window.scrollBy(0, speed * dt);
      requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
  };

  addEventListener("scroll", () => {
    const y = scrollY;
    const stop = boundary();
    const crossingUp = lastY >= stop - EDGE_PX && y < stop - EDGE_PX;
    if (crossingUp && !passing && touch?.mode !== "free") {
      window.scrollTo(0, stop);
      lastY = stop;
      return;
    }
    if (y <= EDGE_PX) passing = false;
    lastY = y;
  }, { passive: true });

  document.addEventListener("touchstart", (e) => {
    const t = e.touches[0];
    const overlay = e.target.closest?.(OVERLAYS);
    const edge = overlay || e.touches.length > 1 ? null : atTop() ? "top" : atBoundary() ? "boundary" : null;
    touch = edge ? { edge, x: t.clientX, y: t.clientY, mode: null, samples: [] } : null;
  }, { passive: true });

  document.addEventListener("touchmove", (e) => {
    if (!touch) return;
    const t = e.touches[0];
    const dx = t.clientX - touch.x;
    const up = touch.y - t.clientY;
    const toward = touch.edge === "top" ? up : -up;
    if (!touch.mode) {
      if (Math.abs(dx) < AXIS_PX && Math.abs(up) < AXIS_PX) return;
      if (Math.abs(dx) > Math.abs(up) || toward <= 0) {
        touch = null;
        return;
      }
      touch.mode = "held";
    }
    e.preventDefault();
    if (touch.mode === "done") return;
    const els = touch.edge === "top" ? [hero] : below;
    if (touch.mode === "held") {
      if (toward < threshold()) {
        pull(els, (touch.edge === "top" ? -1 : 1) * Math.max(0, toward) * RESIST);
        return;
      }
      pull(els, 0);
      if (touch.edge === "boundary") {
        touch.mode = "done";
        toTop();
        return;
      }
      touch.mode = "free";
    }
    window.scrollTo(0, up);
    touch.samples.push({ up, t: e.timeStamp });
    if (touch.samples.length > 5) touch.samples.shift();
  }, { passive: false });

  const end = () => {
    if (!touch) return;
    const { mode, samples, edge } = touch;
    touch = null;
    if (mode === "held") settle(edge === "top" ? [hero] : below);
    if (mode === "free" && samples.length > 1) {
      const first = samples[0];
      const last = samples.at(-1);
      if (last.t > first.t) glide((last.up - first.up) / (last.t - first.t));
    }
  };
  document.addEventListener("touchend", end);
  document.addEventListener("touchcancel", end);

  let wheel = 0;
  let wheelEdge = null;
  let wheelTimer = null;
  document.addEventListener("wheel", (e) => {
    if (e.target.closest?.(OVERLAYS) || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
    const edge = atTop() && e.deltaY > 0 ? "top" : atBoundary() && e.deltaY < 0 ? "boundary" : null;
    if (!edge) return;
    e.preventDefault();
    const els = edge === "top" ? [hero] : below;
    if (edge !== wheelEdge) wheel = 0;
    wheelEdge = edge;
    wheel += Math.abs(e.deltaY);
    clearTimeout(wheelTimer);
    wheelTimer = setTimeout(() => { wheel = 0; settle(els); }, WHEEL_RESET_MS);
    if (wheel < threshold()) {
      pull(els, (edge === "top" ? -1 : 1) * wheel * RESIST);
      return;
    }
    clearTimeout(wheelTimer);
    pull(els, 0);
    if (edge === "top") window.scrollTo({ top: wheel, behavior: "smooth" });
    else toTop();
    wheel = 0;
  }, { passive: false });

  return { toTop };
}
