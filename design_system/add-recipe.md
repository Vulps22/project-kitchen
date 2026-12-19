# Adding things (the + button) and adding a recipe from photos

Agreed with the owner on 2026-12-19. Not built yet.

## The + button

- A round blue button with a white +, at the bottom left of the viewport, always on top (the hazard sits bottom right).
- Tap: a screen-wide context menu. The whole view dims and round icon buttons appear in the middle of the screen, in the card language's style.
- Options: add recipe, add ingredient. Add ingredient is skipped for now, so only add recipe shows until it exists.

## Add recipe, step by step

1. **Take the photos.** Add recipe opens the camera (a plain file picker that asks for the camera on phones, so it works in the Home Assistant app's view of the page and in any browser). One or two photos per recipe, for cards with two sides.
2. **Submit.** The device that submitted shows "Processing new recipe" over its whole screen. No other device shows anything.
3. **Claude reads the card** (headless Claude Code on the same machine as the server, see below) and returns JSON in a fixed shape.
4. **Confirmation page** on the submitting device. The page turns ingredient IDs into names. Every value can be corrected by tapping it and typing the right one: ingredient, quantity, name, source, card code, nutrition.
5. **Confirm.** The server checks the JSON again and inserts the recipe in one transaction.
6. **Now it exists.** Only after confirming does the app see the recipe. It gets no priority: the carousel ranks it by the same rules as every other recipe.

Cancel at any step discards it; nothing reaches the database before confirming.

## What Claude does

A normal Claude Code run on the owner's subscription, with clear instructions for this job. Claude is not locked down in general: other jobs will need it to write to the database. For adding a recipe only, its instructions say:

- Look at the photos and use **select queries only**, to find ingredients by name and get their IDs. Never insert, update or delete: the server does the insert after the owner confirms.
- Put **ingredient IDs only, never names** in the JSON. An ingredient that is not in the database comes back as a new-ingredient entry with the name as printed, and the confirmation page marks it as new so a near-duplicate can be swapped for an existing one.
- Read quantities **exactly as printed**, one line per ingredient, nothing merged or tidied. Flag anything it is unsure of so the confirmation page can highlight it.
- Return the result in a fixed JSON shape (`claude -p --output-format json --json-schema`, read from `structured_output`). If that is missing or `is_error` is set, the job fails and the device says so.

## The recipe image

Kept only if the dish photo can be cut out of the card. Gousto puts the ingredient list on the front; HelloFresh uses most of the front for the photo; neither uses the whole card. Claude finds the photo and crops it with ImageMagick (in Alpine's packages on the Home Assistant box). No photo found means no image, and the recipe keeps its coloured placeholder. The confirmation page shows the crop so a bad one can be dropped.

How well Claude finds the photo's edges is not proven yet: try it on real Gousto and HelloFresh cards before relying on it.

## Recipe data

New recipes are stored exactly like the ones already in the database: `recipes`, `recipe_ingredients` (one `qty` text per ingredient, as printed, plus `alternative_to` for swaps) and `recipe_nutrition`.

## Still to decide

- Where this runs on the Pi. Claude Code 2.1.353 is installed and runs in the Terminal & SSH add-on (Alpine, arm64), under `/data/claude-home`, the only folder that survives an add-on update. Not logged in yet. The kitchen server will need Claude Code in its own container (most likely its own add-on), so this install proves it works there rather than being the final home.
