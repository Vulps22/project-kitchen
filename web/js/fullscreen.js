function outermost() {
  let win = window;
  try {
    while (win.parent !== win && win.parent.document) win = win.parent;
  } catch {
    return win.document;
  }
  return win.document;
}

const target = outermost();

export function isFullscreen() {
  return Boolean(target.fullscreenElement ?? target.webkitFullscreenElement);
}

export function enterFullscreen() {
  if (isFullscreen()) return;
  const root = target.documentElement;
  if (root.requestFullscreen) root.requestFullscreen({ navigationUI: "hide" }).catch(() => {});
  else root.webkitRequestFullscreen?.();
}

export function onFullscreenChange(handler) {
  target.addEventListener("fullscreenchange", handler);
  target.addEventListener("webkitfullscreenchange", handler);
}
