# Adding food by voice

Agreed with the owner on 2026-12-19. Built 2026-12-19; on prod over HTTPS (https://ha.home.vulps.co.uk) since 2026-12-20.

The owner talks through a bag of shopping, a line at a time, and watches the list fill in while they keep going. Claude turns each line into a pantry row. Nothing reaches the database until the owner ticks the list.

## How it goes

1. **Start.** The + menu gets a second action, add food (a microphone). It opens the food list full screen, the same sheet as add recipe, and starts listening.
2. **Talk.** "one apple no use by date next one carrot no use by date next 3 mozzarella 200 grams use by november 2027". The word **next** ends a line. Pauses mean nothing: stutters and long thinking gaps never cut a line short or send half of one. What is being heard shows live at the bottom of the list, so the owner can see the words land.
3. **Each "next" sends the line.** A short beep, the line moves into the list as its own row showing the words spoken and a spinner, and one Claude job starts for that line alone. The owner keeps talking; jobs run side by side.
4. **Rows fill in.** When a job finishes, its row turns into editable fields. A line that names two foods ("an apple and a carrot") becomes two rows in its place. Rows stay in the order they were spoken, whatever order the jobs finish in.
5. **Correct at any time.** Any row can be edited or deleted while listening and other jobs carry on. Nothing stops or resets.
6. **Stop and tick.** The microphone button stops listening; whatever was said after the last "next" becomes the last line. The tick saves every row in one go. The bin throws the list away. The close X only closes the screen: the list stays on the server until it is ticked or binned, so add food on any screen opens it again. Closing while listening keeps what was said.

A line that names no food, or a job that fails, stays in the list with its words and the reason, with try again (failed only) and remove.

The list lives on the server, not in one browser, so the Show, the tablet and the phone all show the same list as it fills (the same live updates as the rest of the app). Any of them can correct it or tick it.

## The list

A vertical list, one row per item:

| image | name | qty | size | unit | use by | place | note |
|---|---|---|---|---|---|---|---|

- **image**: the ingredient's picture. Tap it to take a photo or pick one from the device's gallery (the same two buttons as add recipe). It belongs to the ingredient, so every later card for that food shows it.
- **name**: the ingredient, matched to an existing one by the same rule as recipes (same name apart from case, plural and brand), otherwise marked new. Suggests existing names while typing.
- **qty, size, unit**: "3 mozzarella 200 grams" is qty 3, size 200, unit g. "One apple" is qty 1, no size or unit. No amount said means 1.
- **use by**: the date said, or empty for "no use by date". Best before counts as use by. A month and year means the last day of that month. The words spoken are kept as the date label.
- **place**: fridge or cupboard, as said; if not said, Claude picks from the food and flags it as a doubt (amber), like recipe doubts.
- **note**: only what was said that no other column holds.

## What Claude does

One headless Claude job per line, text only, same login and setup as recipe scans. Its instructions say what comes back, not how:

- the rows the line names, in the shape above, ingredient IDs only for exact matches, otherwise a new name (whole food name, no brand);
- select queries only; never writes;
- doubts listed, fields left empty rather than guessed.

Jobs never touch the list or the database. The server is the only writer: it holds the list, drops each job's rows into that line's slot, and saves on the tick. So parallel jobs cannot conflict and need no MCP or CLI of their own.

Edits always win: fields the owner has changed are never overwritten, and a row only receives a job's answer once, when it first fills in.

## Speech

Words appear on screen as they are spoken, the way project-vocables does it: streaming speech recognition, not recordings sent off after a silence. The page streams the microphone to the server over a websocket; the server feeds a streaming recogniser and sends the words back as they form. "next" is spotted in that stream and cuts the line there. No Claude call happens for speech itself.

The recogniser is sherpa-onnx (the engine vocables uses) with a small streaming model first: Kroko (`sherpa-onnx-streaming-zipformer-en-kroko-2025-08-06`), checked against the owner's Scottish accent. If it is not accurate enough, Nemotron 0.6B streaming (int8, proven on the owner's voice in vocables, about 1 GB while listening) is the step up. The model loads when listening starts and is freed when it stops. "next" gets a hotword boost so it is never missed. Claude jobs run at most 2 at a time; later lines wait in order.

The live box is editable while listening. Tapping it stops the live words writing over it; when the owner finishes (Enter or tapping away) their text replaces what was heard, and anything said afterwards adds on the end. "next" then sends the corrected line.

The owner's plan for accuracy: lots of corrections at first, fewer over time. Every food added lands in `ingredients`, and the recogniser is given those names as hotwords, so it leans towards foods it has seen before. After a month most foods are known and adding is close to hands-free. Fine-tuning on the owner's voice is a later step only if that is not enough.

## Saving

On the tick, in one transaction: new ingredient names are created once, images are saved against their ingredient, and each row becomes a `stock` row (`place`, `item`, `ingredient_id`, amounts, `expires`, `date_label`, `notes`).

Schema changes this needs:

- `stock` gets `count`, `size` and `unit` beside the free-text `qty` (also closes "stock amounts as numbers").
- `ingredients` gets `image`, stored in `images/` like recipe photos.

## Agreed next (not built)

Agreed with the owner on 2026-12-20. Build after the owner has finished re-entering the pantry.

### Shelf life

- Each ingredient has an optional "keeps for" length per place: fridge and cupboard (a food can keep differently in each, e.g. sweet potato should not go in the fridge).
- A row with no date said gets today plus the length for its place. It is shown as an estimate ("est.") so it can be told apart from a printed date, but once saved it is treated exactly like a use by: off the day after.
- When an ingredient has no length yet, the line's Claude job suggests one (amber, like any doubt). On tick the length is saved on the ingredient, so the next time it is instant and the same.
- What the owner says wins: "use within a week" or "going soft" gives that row a shorter date.
- Foods that do not go off (salt, dried pasta) have no length and stay undated.

## Kinds and other names (built 2026-12-20)

### Interchangeable

- Two foods the owner uses in place of each other, both ways: olive oil and vegetable oil (asked 2026-12-20). Either in stock counts for a recipe asking for the other.
- A kind only works one way (mature cheddar counts as cheddar, not the reverse), so this is its own link.

### Kinds

- An ingredient can be a kind of another (`ingredients.kind_of`): whole, semi-skimmed and skimmed milk are kinds of milk; red and white potato are kinds of potatoes; red and brown onion are kinds of onion; mature cheddar is a kind of cheddar.
- A recipe asking for the general food is satisfied by any kind in stock, and the recipe card shows that pack (place and date) on the general line. A recipe asking for a specific kind needs that kind.
- Strict name matching stays: "red potato" is not "potatoes", it is a kind of it.

### Other names

- An ingredient can have other names (`ingredient_names`): "blue milk" is whole milk, "green milk" semi-skimmed, "red milk" skimmed; "mayo" is mayonnaise.
- Claude matches another name the same as the main name, so the row comes back as the stored food, not new. Typed names in the lists resolve the same way.
- Learned from corrections: when Claude returned a row as new ("blue milk") and the owner renamed it before ticking, the spoken name is saved as another name for the food the row ends up as.
- Two names for the same food are one ingredient: duplicates are merged and the dropped name becomes another name.
- Not built yet: a screen to set kinds and other names by hand; the speech hotwords.
