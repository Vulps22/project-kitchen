# Open items

- Recipe ingredients and quantities were read from Gousto card photos and are wrong in places (the model went for short over correct). Needs a re-read approach before "eaten" can subtract amounts.
- Add recipes from a photo: dashboard upload, then headless Claude writes recipe, ingredients, nutrition, card code.
- Weekly plan: scheduled headless Claude fills `meals` with `status = 'planned'`, `source = 'plan'`, using `what_can_i_cook`, `stock_status` and `preferences`.
- Voice: "<ingredient> in the fridge expires <date>" via the project-vocables speech model, then the API.
- No way to add stock or change a date in the dashboard yet; stock only leaves (used up, binned) or gets marked opened.
- Move the database and server to the Home Assistant Pi.
- A streamlined way to add an ingredient with its image, and to add recipe images.
- Shopping list sync to the Home Assistant to-do list.
- Recipe steps on the expanded recipe card.
