import { fill } from "../dom.js";
import { icon } from "../icons.js";
import { openScreenContext } from "../cards/context.js";
import { addRecipe } from "./add-recipe.js";

export function renderAdd(button, actions) {
  fill(button, icon("plus"));
  button.setAttribute("aria-label", "Add");
  button.onclick = () => openScreenContext([
    { icon: "book-plus", label: "Add a recipe", primary: true, run: () => addRecipe(button, actions) },
  ]);
}
