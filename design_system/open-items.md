# Open items

- Recipe quantities were read from card photos and halved into per-person estimates (the model went for short over correct). The fix is re-scanning each card through add recipe (`add-recipe.md`), which stores every printed box size; until then they stay as estimates.
- Shelf life for ingredients: agreed, build after the pantry is re-entered (`add-stock.md`, Agreed next). Kinds and other names are built; there is no screen yet to set them by hand. Speech hotwords from ingredient names: proposed, not agreed yet.
- No way to change a stock date in the dashboard yet.
- Plan history patterns (which meals get skipped, which cravings come back): the data is kept and the planner reads it; there is no screen for it yet.
- No screen to set `short_life` by hand; the starting list is in migration 013.
- Recipe steps on the expanded recipe card.
- Keep-awake can fail after Home Assistant reloads the panel (Silk refuses the sound until a touch). Idea from the owner: when the page sees the refusal, Home Assistant announces it through the Echo Show so someone taps the screen. Later.
