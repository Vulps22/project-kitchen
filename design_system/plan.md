# Plan view

Built 2026-12-20 from the owner's spec (`Kitchen meal planner spec.md`). The planner takes "what do I even make" off him: one tap or a hold does everything, nothing needs typing.

## Layout

- The third segment under the cards: Pantry | Recipes | Plan.
- Top right: one round button (calendar-sync icon) that plans the coming week, or plans it again before its Saturday lock. Once the coming week is locked it plans the week after. While a plan runs the button is off, and every open day tile being reconsidered shows a small spinner in its top right corner: all of the week's open days for a full plan or a re-plan, only the swapped day for a swap. During a full plan the button shows the spinner too, since the week may have no tiles yet. A failure shows on the left in red.
- Per week, a heading in relative words ("This week", "Next week"), Claude's one or two sentence summary in quiet ink, then the days as recipe tiles, three to a row (one on phones), the same tiles as the Recipes view.
- Each day tile: the dish photo, the day as a word ("Tonight" in green, "Tomorrow", "Wednesday", "Yesterday"), the title, source line, and at the foot the reason in plain words, or "Eaten" (green) or "Skipped". Days done or skipped are dimmed. Never a calendar date.
- Tap a day: the expanded recipe card, as anywhere else.
- Hold an open day (today or later): skip (calendar-x) · **swap (shuffle, primary)** · pick (list). Pick opens a sheet titled "Pick for Wednesday" with the recipe search and every recipe as a tile (title, source line, what is missing); the day's current recipe is dimmed. A picked day shows "Your pick", stays fixed, and the rest of the week is re-planned around it. A swapped recipe stays out of the whole week, so it never comes back in a later re-plan. Both re-plan the rest of the week quietly: from any recipe, with a fresh order, until the shopping starts; after that from what is in the house and on the order.
- Under each week's days, "Shopping": its order as pantry-style tiles (photo, name, printed amount, and the state: On the list, Bought, In the house, Taken off the list). Stored and removed items are dimmed.

## Salt reminder

Tapping the chef's hat (cook tonight) shows a toast for 10 seconds: "Remember: use 16 grinds of salt". The number steps down weekly through the app option `salt_grinds` (16, 12, 8, 6, then stays at 6); week 1 is the first week the reminder showed. Context from the owner: 21 grinds is his "pinch", 42 a "generous pinch"; 11 grinds weigh 2 g.

## Craving flag

See `cards.md` (Recipe cards, the carousel).
