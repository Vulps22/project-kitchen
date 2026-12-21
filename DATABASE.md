# Database

SQLite, one file (`kitchen.db`). Schema version 17 (`PRAGMA user_version`). The schema changes only through numbered files in `migrations/`, run in order at start-up by `kitchen/db.py`. The migrations build on the original hand-made database, so they cannot create one from empty.

Every table has a free-text `notes` column: context for the owner and for Claude, never required. Dates are calendar dates (`YYYY-MM-DD`, compared to the local date); events are UTC timestamps (`...Z`).

## Map

```mermaid
erDiagram
    ingredients ||--o{ stock : "is stocked as"
    ingredients ||--o{ recipe_ingredients : "is used in"
    ingredients ||--o{ ingredient_names : "is also called"
    ingredients ||--o{ ingredients : "kind_of"
    ingredients ||--o{ interchangeable : "stands in for"
    ingredients ||--o{ shopping_list : "is bought as"
    recipes ||--o{ recipe_ingredients : needs
    recipes ||--o{ recipe_nutrition : "has per person"
    recipes ||--o{ meals : "is cooked as"
    recipes ||--o{ shopping_list : "asked for"
    recipes ||--o{ cravings : "is fancied as"
    recipes ||--o{ rerolls : "is swapped away as"
    plans ||--o{ meals : "planned"
    plans ||--o{ shopping_list : "ordered"
    recipe_ingredients ||--o{ recipe_amounts : "per box size"
    recipe_ingredients ||--o{ recipe_ingredients : "alternative_to"
```

## Tables

### ingredients

One row per food. Names are the whole food name without any brand, always lowercase (two triggers lower them on insert and rename). "oil" and "olive oil" are different foods.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| id | integer | primary key | |
| name | text | required, unique, lowercase | "red potato", "mature cheddar" |
| notes | text | | |
| always_in | 0/1 | default 0 | Always counts as in stock (water) |
| image | text | | Photo file in `images/`, named `ingredient-<id>-<hash>.jpg` |
| kind_of | integer | → ingredients.id, not itself, no loops | This food is a kind of a more general one (mature cheddar → cheddar) |
| short_life | 0/1 | default 0 | Fresh food that goes off within days (meat, salad leaves, fresh herbs, soft dairy). Kinds inherit it through `short_life_foods`. The planner only ever orders it for a meal planned that week |

A trigger (`ingredients_kind_loop`) refuses a `kind_of` that would make a loop.

### ingredient_names

Other names for an ingredient: what the owner says or a source prints for the same food ("blue milk" is whole milk, "mayo" is mayonnaise). Claude and the server treat a name here exactly like the main name. Names are learned when the owner corrects a row in the food list.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| name | text | primary key, lowercase, not empty | The other name |
| ingredient_id | integer | → ingredients.id, deleted with it | The food it means |
| notes | text | | |

### interchangeable

Pairs of foods the owner uses in place of each other, both ways (olive oil and vegetable oil). Either one in stock counts for a recipe asking for the other.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| a | integer | → ingredients.id, `a < b` | One food |
| b | integer | → ingredients.id | The other |
| notes | text | | |

### stock

What is in the house: one row per pack or item.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| id | integer | primary key | |
| place | text | `fridge` or `cupboard` | Where it is kept |
| section | text | default `main` | Shelf or drawer inside the place |
| item | text | required | Name as shown on the pack card |
| ingredient_id | integer | → ingredients.id | The food it is (nullable for odd items) |
| qty | text | | Amount as text ("2 x 200g", "pack") |
| count | real | above 0 | How many |
| size | real | above 0 | Size of one |
| unit | text | | g, kg, ml, l |
| expires | date | `YYYY-MM-DD` | Use by. Best before counts as use by |
| date_label | text | | The date as printed or said |
| notes | text | | |
| marked_off | 0/1 | default 0 | Known to be gone, for undated items only |
| added_at | timestamp | default now (UTC) | |
| opened_at | timestamp | | When it was opened |

### recipes

| Column | Type | Rules | Meaning |
|---|---|---|---|
| id | integer | primary key | |
| name | text | required, unique with source | |
| source | text | required | Gousto, HelloFresh, ... |
| card_code | text | | Code printed on the card (R-865, HF-5) |
| opinion | text | `none`, `liked`, `disliked` | A disliked recipe is never suggested |
| image | text | | Dish photo in `images/`, named `recipe-<id>-<hash>.jpg` |
| notes | text | | |

### recipe_ingredients

One row per ingredient a recipe uses. The same ingredient can appear twice for different uses (water for the sauce, water for the breadcrumbs).

| Column | Type | Rules | Meaning |
|---|---|---|---|
| id | integer | primary key | |
| recipe_id | integer | → recipes.id | |
| ingredient_id | integer | → ingredients.id | |
| alternative_to | integer | → recipe_ingredients.id in the same recipe | This row is a swap for another row (pork mince or beef mince) |
| pantry | 0/1 | default 0 | A store-cupboard item the recipe assumes you have |
| notes | text | | What this use is ("for the sauce") |

Two triggers make sure a swap points at a non-swap row of the same recipe.

### recipe_amounts

How much of an ingredient, per box size, exactly as the source prints it. Only sizes a source printed are stored: amounts are never scaled.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| recipe_ingredient_id | integer | → recipe_ingredients.id, deleted with it | |
| serves | integer | above 0; key with the row | Box size in people |
| printed | text | required | The amount as printed ("1½ x 50g") |
| count | real | above 0 | 1.5 |
| size | real | above 0 | 50 |
| unit | text | | g |
| estimated | 0/1 | default 0 | A halved guess from an early read; never do arithmetic on it |
| notes | text | | |

### recipe_nutrition

Nutrition per person, per box size and variant, as printed.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| recipe_id | integer | → recipes.id; key with variant and serves | |
| variant | text | default `standard` | `standard`, or a named variant |
| serves | integer | above 0 | Box size it was printed for |
| swap_ingredient_id | integer | → ingredients.id | The swap this variant is for |
| serving_g, energy_kj, energy_kcal, fat_g, sat_fat_g, carbs_g, sugars_g, fibre_g, protein_g, salt_g | real | | Per person |
| notes | text | | |

### plans

One row per planning run. A full plan is the Sunday plan for a week (Sunday to Saturday dinners) with its order; a light plan is a quick re-plan after a skip, swap or change, from what is in the house and on the order, unless the shopping has not started (see `ordered`). Kept as history.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| id | integer | primary key | |
| week_start | date | the Sunday | The week the plan is for |
| mode | text | `full`, `light` | |
| reason | text | | Why it ran ("the Saturday plan", "skipped a meal", "asked to swap a meal") |
| created_at | timestamp | default now (UTC) | |
| notes | text | | Claude's summary of the week, shown on the plan view |
| ordered | 0/1 | default 0 | This plan set the week's order: every full plan, and a light plan made on or before the week's Sunday while nothing on the order is ticked on the list (a row stored without a tick first was not bought). Such a light plan may use any recipe; the open order is rebuilt from it, keeping rows that are still wanted with the same amount |

### meals

What was planned and what happened, by day. A planned row is never overwritten or deleted: when a meal is eaten, skipped, swapped or re-planned, `outcome` records it on the planned row, and an eaten meal is always its own `eaten` row. So planned and eaten can be compared later.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| id | integer | primary key | |
| day | date | `YYYY-MM-DD` | |
| recipe_id | integer | → recipes.id | |
| status | text | `planned`, `eaten` (`skipped` is no longer written) | |
| source | text | `plan`, `suggested`, `picked` | Who chose it: the planner, a carousel suggestion, or the owner |
| updated_at | timestamp | default now (UTC) | |
| notes | text | | For planner rows, the reason in plain words ("uses the mince before it goes") |
| plan_id | integer | → plans.id | The planning run that made this row |
| outcome | text | `eaten`, `skipped`, `swapped`, `replaced`; empty while open | What happened to a planned row. Eaten: this meal was eaten. Skipped: not eaten that day, or the day was skipped. Swapped: another meal took its place (cook tonight, swap, or a light re-plan). Replaced: the whole week was planned again before the lock |

At most one open planned meal (no outcome) per day.

### shopping_list

What the app has asked to buy, mirrored to the Home Assistant to-do list (`kitchen/shopping_sync.py`). Rows are never deleted: they are the history of what was bought, stored or dropped. Open means not bought, not stored and not dropped.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| id | integer | primary key | |
| ingredient_id | integer | → ingredients.id | At most one open row per ingredient |
| recipe_id | integer | → recipes.id | The recipe that asked for it |
| added_at | timestamp | default now (UTC) | |
| done_at | timestamp | | Bought: ticked on the Home Assistant list (unticking clears it), or stored |
| notes | text | | For a planner top-up, the reason |
| amount | text | | The printed amount for the smallest printed box size, as printed; shown after the name on the list |
| ha_uid | text | | The Home Assistant to-do item id, once pushed |
| stored_at | timestamp | | Logged into the fridge or cupboard: a stock row for this food (or a kind of it) was added. The item then leaves the Home Assistant list |
| dropped_at | timestamp | | Removed from the Home Assistant list by hand before it was stored, or a later plan's order no longer wants it |
| plan_id | integer | → plans.id | The plan whose order it is on (`plans.ordered`). A plan's order is pushed to Home Assistant from the day before its week starts (the Saturday), never earlier |

A trigger (`stock_stores_shopping`) sets `stored_at` (and `done_at` if unset) on every open or bought row whose food the new stock counts for, however the stock was added.

### cravings

The craving flag: one tap on a recipe means "I quite fancy this soon", to be worked into the menu within 2 weeks. A one-off, not a lasting preference. Rows are kept as history, so cravings that keep coming back show up.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| id | integer | primary key | |
| recipe_id | integer | → recipes.id, deleted with it | At most one open flag per recipe |
| flagged_at | timestamp | default now (UTC) | |
| planned_day | date | | The day the planner put it on |
| cleared_at | timestamp | set together with `cleared_by` | |
| cleared_by | text | `cooked`, `unflagged`, `expired` | Cooked: a meal of it was eaten. Unflagged: tapped off. Expired: 14 days passed without it being chosen; it clears quietly (`kitchen/cravings.py`) |
| notes | text | | |

Two triggers clear the open flag when a meal of the recipe is eaten (inserted as eaten, or a planned meal marked eaten).

### preferences

Free-text notes about the household for Claude (food likes, safe foods, diet, portions, exclusions). Set in the Kitchen app's Configuration tab in Home Assistant (option `preferences`); on start the server replaces these rows with the option's list when it differs.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| id | integer | primary key | |
| category | text | required | `food_preference`, `diet`, `household`, `exclusion` |
| topic | text | required | For an exclusion, a food name: every recipe with a food whose name contains it (or a kind of that food) is never recommended, in the plan or the carousel |
| note | text | required | |
| added | date | default today | |
| notes | text | | |

### rerolls

One row per swap he asked for on the plan view. The swapped recipe is not planned again on any day of that week.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| id | integer | primary key | |
| week_start | date | the Sunday | The week of the swapped day |
| day | date | | The day he swapped |
| recipe_id | integer | → recipes.id | The recipe he swapped away |
| created_at | timestamp | default now (UTC) | |

### settings

Small values the app keeps.

| Column | Type | Rules | Meaning |
|---|---|---|---|
| key | text | primary key | `salt_reminder_started`: the date the salt reminder first showed (week 1 of the schedule) |
| value | text | required | |
| notes | text | | |

## Views

Computed on every read, never stored.

| View | What it gives |
|---|---|
| `stock_status` | Every stock row plus `status` (`off` when past its date or marked off, `undated`, `ok`) and `days_left`. An item is off from the day after its date. |
| `counts_for` | For each ingredient, every ingredient its stock counts for: itself, every food above it through `kind_of`, and its interchangeable partners. |
| `on_hand` | Ingredients you have: stock that is not off, through `counts_for`, plus `always_in` foods. Use this, never `stock_status` directly, to decide what is missing. |
| `short_life_foods` | Every short-life ingredient: those with `short_life` set and every kind of them, at any depth. |
| `what_can_i_cook` | Per recipe: `needed` (ingredient slots; a row and its swaps are one slot), `have`, and `missing` (names, swaps joined with "or"). |

## Indexes

- `recipe_ingredients` by recipe and by ingredient.
- `meals` by day, and one open planned meal per day (unique).
- `plans` by week.
- `shopping_list`: one open row per ingredient (unique; open = not bought, stored or dropped).
- `ingredient_names` by ingredient.
- `cravings`: one open flag per recipe (unique).
- `rerolls`: by week.

## Size on 2026-12-20

| Table | Rows |
|---|---|
| recipes | 43 |
| recipe_ingredients | 524 |
| recipe_amounts | 638 |
| recipe_nutrition | 71 |
| ingredients | 158 |
| ingredient_names | 22 |
| interchangeable | 1 |
| stock | 85 |
| meals | 2 |
| shopping_list | 1 |
| preferences | 3 |
