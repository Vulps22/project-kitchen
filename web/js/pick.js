import { h } from "./dom.js";

export function pickPhotos(onPicked, { camera }) {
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
