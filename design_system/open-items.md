# Open items

- Recipe quantities were read from card photos and halved into per-person estimates (the model went for short over correct). The fix is re-scanning each card through add recipe (`add-recipe.md`), which stores every printed box size; until then they stay as estimates.
- Weekly plan: scheduled headless Claude fills `meals` with `status = 'planned'`, `source = 'plan'`, using `what_can_i_cook`, `stock_status` and `preferences`.
- Shelf life for ingredients: agreed, build after the pantry is re-entered (`add-stock.md`, Agreed next). Kinds and other names are built; there is no screen yet to set them by hand. Speech hotwords from ingredient names: proposed, not agreed yet.
- No way to change a stock date in the dashboard yet.
- Shopping list sync to the Home Assistant to-do list.
- Recipe steps on the expanded recipe card.
- Keep-awake can fail after Home Assistant reloads the panel (Silk refuses the sound until a touch). Idea from the owner: when the page sees the refusal, Home Assistant announces it through the Echo Show so someone taps the screen. Later.
