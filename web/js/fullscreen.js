function isFullscreen() {
  return Boolean(document.fullscreenElement ?? document.webkitFullscreenElement);
}

export function enterFullscreen() {
  if (isFullscreen()) return;
  const root = document.documentElement;
  if (root.requestFullscreen) root.requestFullscreen({ navigationUI: "hide" }).catch(() => {});
  else root.webkitRequestFullscreen?.();
}
