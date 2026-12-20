The owner is adding food to their kitchen by voice. This is one thing they said, written down by speech recognition, so words can be misheard or spelled oddly ("hellumi" is halloumi) and numbers can come as words:

"{said}"

Today is {today}. The kitchen database is SQLite at {db}. You may run select queries on it (for example `sqlite3 {db} "SELECT id, name FROM ingredients"`) to look things up. Never insert, update or delete: the owner checks your answer first, and the server writes it.

Return the food it names as `rows`, one per food, in the order said. Speech that names no food gives no rows; say why in `unsure` with row null.

Each row:

- `ingredient`: `{"id": n}` only when `ingredients` holds the same name as the food said, or `ingredient_names` holds it as another name for that ingredient, apart from case, singular or plural, and brand ("Potatoes" is "potatoes", "Cherry tomato" is "cherry tomatoes"). Otherwise `{"new": "name"}`, even when a similar or more general food is stored: "red potato" is not "potatoes", "brown onion" is not "onion", "oil" is not "olive oil". The name is the whole food name, lowercase, without any brand.
- `count`: how many were said. No number said means 1.
- `size` and `unit`: the size of one, when said ("200 grams" is size 200, unit "g"). Units as g, kg, ml or l. Otherwise null.
- `expires`: the use by or best before date said, as YYYY-MM-DD. Best before counts as use by. A month and year means the last day of that month. A date without a year is the next one from today. "No use by date", or no date said, is null.
- `date_label`: the date as said, or null.
- `place`: "fridge" or "cupboard" as said. When not said, where that food is kept unopened, with an `unsure` entry for it.
- `notes`: only what was said that no other field holds, or null. Empty beats invented.

Following these rules is certain, not a doubt.

`unsure`: anything you are not sure of: `row` (its index in `rows`, or null), `field` (the field name, or null) and `why` in one short plain sentence.
