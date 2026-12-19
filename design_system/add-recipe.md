# Adding things (the + button) and adding a recipe from photos

Agreed with the owner on 2026-12-19. Built and tested locally on 2026-12-19; it needs Claude Code inside the Home Assistant app before it works on prod (see Where it runs).

## The + button

- A round blue button with a white +, at the bottom left of the viewport, always on top (the hazard sits bottom right).
- Tap: a screen-wide context menu. The whole view dims and round icon buttons appear in the middle of the screen, in the card language's style. Add recipe is a book with a plus.
- Options: add recipe, add ingredient. Add ingredient is skipped for now, so only add recipe shows until it exists.

## Add recipe, step by step

1. **Take the photos.** Add recipe opens a full-screen photos panel that grows out of the + button, with two buttons: camera (takes one photo) and gallery (picks several photos or screenshots). Both are plain file inputs, so they work in the Home Assistant app's view of the page and in any browser. As many images as the recipe needs: both sides of a card, or screenshots from the Gousto app. Each photo shows with an X; the tick appears once there is one and submits.
2. **Submit.** The device that submitted shows "Processing new recipe" over its whole screen, with a running clock and Claude's progress underneath as it works: what it says out loud (one short sentence each time it learns something: which recipe, already stored or new, box sizes, swaps) in full ink, and what it is doing ("Looking at photo-1.png", "Look up recipe and ingredients") in small grey. Claude's thinking itself is not available in headless runs. No other device shows anything.
3. **Claude reads the images** (headless Claude Code on the same machine as the server, see below) and returns JSON in a fixed shape. It also says whether the recipe is already in the database.
4. **Confirmation page** on the submitting device. The page turns ingredient IDs into names and shows which box sizes the scan covers (for example 2, 3 and 4 people from a card, 1 person from the app), and whether it is a new recipe or an update to an existing one (a menu switches between new and any existing recipe). Every value can be corrected by tapping it and typing the right one: ingredient, printed amount, count, size, unit, note, name, source, card code, nutrition. Values look like plain text with a dashed underline until tapped. Each ingredient is its own card: name (suggests existing ingredients; a name not in the database is marked "new"), a pantry toggle, a note, a "swap for" menu, a trash button, and one box per box size with the printed amount over its count × size unit. A + under the list adds an ingredient. Claude's doubts are listed in amber under the tick, and the fields they name are marked amber too. The dish photo shows whole, with a button to drop or keep it.
5. **Confirm.** The server checks the JSON again and writes it in one transaction. A new recipe is inserted. A known recipe keeps its ID, likes and meal history; only the box sizes in this scan are added or replaced, and sizes it does not cover stay as they are. A blank never wipes what is stored: an empty card code keeps the stored one, and an ingredient with no printed amount keeps its stored amount for that size. Scanned ingredients are matched to the recipe's existing rows by ingredient and note, so scanning the same recipe twice gives the same rows. A new ingredient name is created once and reused (water for the breadcrumbs and water for the sauce are one ingredient, two rows).
6. **Now it exists.** Only after confirming does the app see the recipe. It gets no priority: the carousel ranks it by the same rules as every other recipe.

Cancel at any step discards it; nothing reaches the database before confirming.

## What Claude does

Claude's instructions describe the **result** wanted, never the method. No "rotate", "crop the left half" or "look in the table": Claude works that out per card. Steps in the prompt would be wrong the day a card or a photo looks different.

A normal Claude Code run on the owner's subscription, with clear instructions for this job. Claude is not locked down in general: other jobs will need it to write to the database. For adding a recipe only, its instructions say:

- Look at the photos and use **select queries only**, to find ingredients by name and get their IDs. Never insert, update or delete: the server does the insert after the owner confirms.
- Put **ingredient IDs only, never names** in the JSON. An ID only when the database holds the same name as printed (case, plural and brand aside); a more specific or merely similar food is a new ingredient: "red potato" is not "potatoes", "brown onion" is not "onion". An ingredient that is not in the database comes back as a new-ingredient entry with the whole food name the source prints, without the brand ("olive oil" stays "olive oil", plain "oil" stays "oil", "Aunt Bessie's roast potatoes" is "roast potatoes"), and the confirmation page marks it as new so a near-duplicate can be swapped for an existing one.
- Give **every box size the source prints**, each as its own set of amounts: the printed text exactly as shown, plus the count, size and unit it means ("1½ x 50g" is count 1.5, size 50, unit g; "1" courgette is count 1, no size or unit). Nothing merged, tidied, halved or worked out: a size the source does not print is not returned.
- Give the nutrition for each box size it prints, per person, with any swap's own nutrition as its own variant.
- Include **everything the recipe needs**, pantry items too ("You need: olive oil, pepper, salt", "Pantry: salt for the breadcrumbs"), marked as pantry. They are how the owner finds out before cooking that something is missing. An ingredient listed with no amount means 1 of it (the Gousto app lists "Tomato" for 1 person); a pantry item with no printed amount has no amounts.
- **Notes carry only what the source says, never Claude's own explanation.** "Water for the sauce" gives the note "for the sauce"; plain "Water" gives no note. Storage advice ("Store in the Fridge") is kept; anything another field already holds ("Not Included" on a pantry item) is left out. Leave a note empty rather than guess what something is for. The same goes for every field: empty or null beats invented, and doubts go in the `unsure` list, not in notes.
- Say whether the recipe is already in the database, and which.
- Flag anything it is unsure of so the confirmation page can highlight it.
- Return the result in a fixed JSON shape (`claude -p --output-format json --json-schema`, read from `structured_output`). If that is missing or `is_error` is set, the job fails and the device says so.

## The recipe image

The result asked for: the dish photo, and nothing else from the card or screen, upright, saved as an image file at a path the server gives. Sources differ (Gousto card: photo on the left of the only side; HelloFresh: most of the front; Gousto app: the top of the screen) and photos arrive at any angle, so Claude decides per image how to get there, with whatever tools the box has (ImageMagick is installed). If there is no dish photo, it says so and the recipe keeps its coloured placeholder. The confirmation page shows the image so a bad one can be dropped.

Test inputs from the owner (2026-12-19), all three already in the database with halved estimates, all read correctly:

- Gousto card R-2782, Warm Halloumi Salad (recipe 27): one side, x2/x3/x4 columns.
- HelloFresh card 5, Chinese Style Glazed Meatballs (recipe 39): two sides photographed sideways, 2P/3P/4P columns, a beef mince swap with its own nutrition.
- Gousto app screenshots, Halloumi Burger R-865 (recipe 1): 1-person amounts ("Halloumi (200g) X 0.5") and 1-person-box nutrition.

## Recipe data

Recipes come in box sizes: cards print 2, 3 and 4 people, the Gousto app prints 1. All of them are kept, so a meal can later be shown (and checked against stock) for the number of people cooking.

Every table has a free-text `notes` column (semicolon-separated, for the owner and for Claude as context), each about its own level:

| Table | Holds | Its notes are about | Example note |
|---|---|---|---|
| `ingredients` | the food | the food itself | water: "safe food" |
| `recipes` | the recipe, plus an image path | the recipe | "too much meat causes queasiness" |
| `recipe_ingredients` | each use of an ingredient in a recipe: own `id`, `pantry` flag, `alternative_to` (the `recipe_ingredients` row it can replace) | how this recipe uses it, the same for every box size | "for the sauce" |
| `recipe_amounts` | how much for each box size: key `(recipe_ingredient_id, serves)`, `printed` ("1½ x 50g"), `count` (1.5), `size` (50), `unit` (g), `estimated` | this quantity | |
| `recipe_nutrition` | per person, keyed by recipe, variant and `serves` | the figures | |

- The same ingredient can appear twice in a recipe (water for the breadcrumbs, water for the sauce): two `recipe_ingredients` rows told apart by their notes, never merged.
- Only sizes a source prints are stored; a size that is not stored is not offered, never scaled.
- Pantry items count like any other ingredient: a recipe whose pantry items are not in stock is missing them, in the carousel too.
- `preferences` stays for rules about the owner or household that are not tied to one item (cooking for one, the salt and fat balance).

The existing 39 recipes hold halved, per-person estimates from an earlier read ("120g (240g for 2)"), stored as `serves` 1 with `estimated` set, and their nutrition as `serves` 2. Scanning a card or the app adds the real sizes; a real 1-person scan replaces the estimates.

Stock quantities are still free text, so "do I have enough for 4" needs stock amounts as numbers too: a separate change, with stock entry.

## Where it runs

Inside the kitchen app on Home Assistant, next to the server that starts it. Claude Code is installed into the app's persistent storage when the app starts (the image stays small and Claude Code can update itself), and logs in with a long-lived token from `claude setup-token` on the owner's subscription, kept as a hidden app option. The trial install in the Terminal & SSH app (`/data/claude-home`) goes once this works.

## How it is built

- `kitchen/card_prompt.md`: Claude's instructions. `kitchen/card_reader.py`: runs `claude -p` with the JSON schema and `--output-format stream-json`, passing each progress line to the scan job as it arrives (also a command line: `python3 -m kitchen.card_reader <folder> --db ... --image-out ... --save ...`).
- `kitchen/scans.py`: uploads and read jobs, kept in memory. Photos go to `scans/<id>/` next to the database; the folder is emptied when the server starts. `kitchen/recipe_save.py`: checks a confirmed draft and writes it.
- API: `POST api/scans` (multipart, field `image`), `GET api/scans/<id>` (status reading, ready or failed, with the draft), `GET api/scans/<id>/image`, `POST api/scans/<id>/confirm` (`draft`, `keep_image`), `DELETE api/scans/<id>` (cancel; stops Claude). `GET api/ingredient-names` feeds the name suggestions.
- Kept dish photos are `images/recipe-<id>.jpg` next to the database, served at `api/images/<name>`, and named in `recipes.image`.
- Page: `web/js/views/add.js` (+ button and menu), `add-recipe.js` (photos, processing, failure), `recipe-confirm.js` (the confirmation page), `web/js/cards/sheet.js` (the full-screen panel shared with warnings).

## Still to prove

- The phone camera and a full-size upload through the Home Assistant app's sidebar panel, on the owner's phone.
