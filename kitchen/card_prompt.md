You are adding a recipe to a kitchen database from the images in this folder: {images}.

They show one recipe: a recipe card (one or both sides) or screenshots from a recipe app. The database is SQLite at {db}. You may run select queries on it (for example `sqlite3 {db} "SELECT id, name FROM ingredients"`) to look things up. Never insert, update or delete: the owner checks your answer first, and the server writes it.

The owner watches your progress on a screen while you work. Each time you learn something about the recipe, write it as one short plain sentence before carrying on: what the recipe is, whether it is already in the database, which box sizes are printed, swaps, anything you cannot read. No markdown, no lists, under 15 words each.

Return JSON in the shape you were given. What each part must hold:

**existing_recipe_id**: the id from `recipes` if this recipe is already in the database (same recipe, even if the stored name differs slightly), otherwise null.

**recipe**: the name, source (the company, for example Gousto or HelloFresh) and card code exactly as printed. No card code printed: null.

**ingredients**: everything the recipe needs, named anywhere in the images (front, back, any list or step), in the source's order. An item named in more than one place for the same use is one entry. That includes pantry or "you need" items such as oil, salt, pepper or water, with `pantry` true; everything delivered or listed as a main ingredient has `pantry` false. Nothing merged: if the same food is listed twice (water for the breadcrumbs, water for the sauce), it is two entries.
- `ingredient`: `{"id": n}` only when `ingredients` holds the same name the source prints, or `ingredient_names` holds it as another name for that ingredient, apart from case, singular or plural, and brand ("Potatoes" is "potatoes", "Cherry tomato" is "cherry tomatoes"). Otherwise `{"new": "name"}`, even when a similar or more general food is stored: "red potato" is not "potatoes", "brown onion" is not "onion", "oil" is not "olive oil", "vegetable stock mix" is not "veg stock". What the recipe is already stored with does not change this. Never both. The name is the whole food name the source prints, without any brand: "olive oil" and "vegetable oil" stay as they are, plain "oil" stays "oil", and "Aunt Bessie's roast potatoes" is "roast potatoes".
- `alternative_to`: when the source offers this as a swap for another listed ingredient, the position (from 0) of that ingredient in this list; otherwise null.
- `amounts`: one entry for each number of people the source prints an amount for (for example 2, 3 and 4 from a card, or 1 from the app), and none for numbers it does not print. `printed` is the amount exactly as shown ("1½ x 50g", "2 sachets", "1"). `count`, `size` and `unit` are what it means: "1½ x 50g" is count 1.5, size 50, unit "g"; "250ml" is count 1, size 250, unit "ml"; "2 sachets" is count 2, no size, unit "sachet"; "1" is count 1, no size or unit. Nothing worked out, halved or scaled. An ingredient listed with no amount means 1 of it: for each number of people the source covers, `printed` "1", count 1, no size or unit (for example "Tomato" in the app's list for 1 person). This is certain, not a doubt. Pantry items are the exception: a pantry item with no printed amount has no amounts.

**nutrition**: one entry per number of people and variant the source prints nutrition for, per person (per serving), as printed. A swap's own nutrition column is a separate variant ("custom") with `swap` set to the position of the swapped-in ingredient; otherwise variant "standard" and `swap` null. Values not printed are null.

**notes** (on the recipe, an ingredient or an amount): only what the source itself says about that item, for example "for the sauce" from "Water for the sauce". Plain "Water" has no note. Storage advice like "Store in the Fridge" is a note. Leave out anything another field already holds, such as "Not Included" when the item is pantry. Never write your own explanation of what something is for.

**image**: the dish photo from the source, and nothing else from the card or screen, upright, saved as a JPEG at {image_out}. Then "found". If the images show no dish photo, "none".

**unsure**: anything you could not read with confidence, as `where` (for example "ingredients[3].amounts[1]") and `why`. Empty or null beats a guess: put doubts here, never in notes.
