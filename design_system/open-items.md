# Open items

- Recipe quantities were read from card photos and halved into per-person estimates (the model went for short over correct). The fix is re-scanning each card through add recipe (`add-recipe.md`), which stores every printed box size; until then they stay as estimates.
- Add recipes from photos: designed in `add-recipe.md` (box sizes, schema, where Claude runs), not built. Still to prove: the phone camera and upload through the Home Assistant app.
- Stock amounts as numbers, so "do I have enough for 4" can be answered.
- Weekly plan: scheduled headless Claude fills `meals` with `status = 'planned'`, `source = 'plan'`, using `what_can_i_cook`, `stock_status` and `preferences`.
- Voice: "<ingredient> in the fridge expires <date>" via the project-vocables speech model, then the API.
- No way to add stock or change a date in the dashboard yet; stock only leaves (used up, binned) or gets marked opened.
- A streamlined way to add an ingredient with its image, and to add recipe images.
- Shopping list sync to the Home Assistant to-do list.
- Recipe steps on the expanded recipe card.
