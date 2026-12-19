# Adding things (the + button) and adding a recipe from photos

Agreed with the owner on 2026-12-19. Not built yet.

## The + button

- A round blue button with a white +, at the bottom left of the viewport, always on top (the hazard sits bottom right).
- Tap: a screen-wide context menu. The whole view dims and round icon buttons appear in the middle of the screen, in the card language's style.
- Options: add recipe, add ingredient. Add ingredient is skipped for now, so only add recipe shows until it exists.

## Add recipe, step by step

1. **Take the photos.** Add recipe opens the camera (a plain file picker that asks for the camera on phones, so it works in the Home Assistant app's view of the page and in any browser). As many images as the recipe needs: both sides of a card, or screenshots from the Gousto app.
2. **Submit.** The device that submitted shows "Processing new recipe" over its whole screen. No other device shows anything.
3. **Claude reads the images** (headless Claude Code on the same machine as the server, see below) and returns JSON in a fixed shape. It also says whether the recipe is already in the database.
4. **Confirmation page** on the submitting device. The page turns ingredient IDs into names and shows which box sizes the scan covers (for example 2, 3 and 4 people from a card, 1 person from the app), and whether it is a new recipe or an update to an existing one. Every value can be corrected by tapping it and typing the right one: ingredient, printed amount, count, size, unit, name, source, card code, nutrition.
5. **Confirm.** The server checks the JSON again and writes it in one transaction. A new recipe is inserted. A known recipe keeps its ID, likes and meal history; only the box sizes in this scan are added or replaced, and sizes it does not cover stay as they are.
6. **Now it exists.** Only after confirming does the app see the recipe. It gets no priority: the carousel ranks it by the same rules as every other recipe.

Cancel at any step discards it; nothing reaches the database before confirming.

## What Claude does

Claude's instructions describe the **result** wanted, never the method. No "rotate", "crop the left half" or "look in the table": Claude works that out per card. Steps in the prompt would be wrong the day a card or a photo looks different.

A normal Claude Code run on the owner's subscription, with clear instructions for this job. Claude is not locked down in general: other jobs will need it to write to the database. For adding a recipe only, its instructions say:

- Look at the photos and use **select queries only**, to find ingredients by name and get their IDs. Never insert, update or delete: the server does the insert after the owner confirms.
- Put **ingredient IDs only, never names** in the JSON. An ingredient that is not in the database comes back as a new-ingredient entry with the name as printed, and the confirmation page marks it as new so a near-duplicate can be swapped for an existing one.
- Give **every box size the source prints**, each as its own set of amounts: the printed text exactly as shown, plus the count, size and unit it means ("1½ x 50g" is count 1.5, size 50, unit g; "1" courgette is count 1, no size or unit). Nothing merged, tidied, halved or worked out: a size the source does not print is not returned.
- Give the nutrition for each box size it prints, per person, with any swap's own nutrition as its own variant.
- Leave out things the source lists as not included (oil, salt, pepper, water).
- Say whether the recipe is already in the database, and which.
- Flag anything it is unsure of so the confirmation page can highlight it.
- Return the result in a fixed JSON shape (`claude -p --output-format json --json-schema`, read from `structured_output`). If that is missing or `is_error` is set, the job fails and the device says so.

## The recipe image

The result asked for: the dish photo, and nothing else from the card or screen, upright, saved as an image file at a path the server gives. Sources differ (Gousto card: photo on the left of the only side; HelloFresh: most of the front; Gousto app: the top of the screen) and photos arrive at any angle, so Claude decides per image how to get there, with whatever tools the box has (ImageMagick is installed). If there is no dish photo, it says so and the recipe keeps its coloured placeholder. The confirmation page shows the image so a bad one can be dropped.

Test inputs from the owner (2026-12-19, not run yet), all three already in the database with halved estimates:

- Gousto card R-2782, Warm Halloumi Salad (recipe 27): one side, x2/x3/x4 columns.
- HelloFresh card 5, Chinese Style Glazed Meatballs (recipe 39): two sides photographed sideways, 2P/3P/4P columns, a beef mince swap with its own nutrition.
- Gousto app screenshots, Halloumi Burger R-865 (recipe 1): 1-person amounts ("Halloumi (200g) X 0.5") and 1-person-box nutrition.

## Recipe data

Recipes come in box sizes: cards print 2, 3 and 4 people, the Gousto app prints 1. All of them are kept, so a meal can later be shown (and checked against stock) for the number of people cooking.

- `recipes`: unchanged, plus an image path.
- `recipe_ingredients`: which ingredients a recipe uses, and `alternative_to` for swaps. One row per ingredient; the `qty` column goes once the old amounts have moved.
- `recipe_amounts` (new): how much for each box size. One row per recipe, ingredient and `serves`: `printed` (the text as shown, "1½ x 50g"), `count` (1.5), `size` (50), `unit` (g), `estimated` (true only for amounts nobody read off a source).
- `recipe_nutrition`: gains `serves`, since nutrition is per person for a given box size (the Gousto app's 1-person box is 656 kcal where the 2-person card differs). Key: recipe, variant, serves.
- Only sizes a source prints are stored; a size that is not stored is not offered, never scaled.

The existing 39 recipes hold halved, per-person estimates from an earlier read ("120g (240g for 2)"). The migration moves them into `recipe_amounts` as `serves` 1 with `estimated` set, and their nutrition as `serves` 2 (what the cards print). Scanning a card or the app then adds the real sizes; a real 1-person scan replaces the estimates.

Stock quantities are still free text, so "do I have enough for 4" needs stock amounts as numbers too: a separate change, with stock entry.

## Where it runs

Inside the kitchen app on Home Assistant, next to the server that starts it. Claude Code is installed into the app's persistent storage when the app starts (the image stays small and Claude Code can update itself), and logs in with a long-lived token from `claude setup-token` on the owner's subscription, kept as a hidden app option. The trial install in the Terminal & SSH app (`/data/claude-home`) goes once this works.

## Still to prove

- The phone camera and a full-size upload through the Home Assistant app's sidebar panel (a test button first, on the owner's phone).
