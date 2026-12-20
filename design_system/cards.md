# Card language

Agreed with the owner on 2026-12-19 and built the same day. Shared pieces: `web/js/cards/expand.js` (flip and expand), `web/js/cards/context.js` (round icon buttons, context dimming only the held card), `web/js/cards/hold.js` (press and hold, right-click), `web/js/icons.js` with Lucide 1.94.0 SVGs in `web/icons/` (ISC licence alongside).

The page is made of objects you handle, not lists you read. Every card has three levels: look at it (front), tap it to learn more (expanded card), hold it to act on it (context).

## Rules

1. **Front = summary.** Image at the top (the recipe's dish photo when it has one, otherwise a plain coloured block), name at the bottom, a few key facts. No buttons and no tags on a front.
2. **Tap flips.** The card turns 180 degrees and expands into an *expanded card* that fills the viewport, less a small see-through margin where the dimmed page shows. Never larger than the viewport. The card's frame never moves or grows: it stays viewport-sized with its rounded border always fully visible. Its content may scroll **inside** that border, all of it as one piece (image, header, context buttons and body), clipped at the edges so the content reads as contained in the card. Nothing inside sticks (the Echo Show has little room). The back expands on what the front shows, never adds unrelated things. Close with the round X button pinned in the frame's top-right corner (it stays put while the content scrolls), by tapping the see-through margin, or with Escape. Actions on an expanded card never close it: the card refreshes its own content in place from fresh data (a toggled like, a pack gone, "None left in the house"). While a card is open the page behind is locked and the scroll gate ignores touches on it.
3. **Hold (or right-click) = context.** Only the held card dims, and up to 5 round icon buttons appear in a row centred on that card, never outside it (on small tiles the row shrinks to fit). The rest of the page stays as it is; tapping anywhere off the buttons closes the context. The middle one is the primary action and slightly larger. Context depends on the item's state (an expired ingredient gets different actions from one in date). The context layer is a quick pop-up, not a card, so it closes once an action is picked.
4. **Context buttons in an expanded card** sit near the top, directly under the card's header.
5. **Icons only.** No words and no emoji on buttons. Round buttons in the house style of the old heart button: quiet surface, one-colour glyph in theme colours, primary larger. Glyphs from Lucide (open-source line icons), vendored, not hand drawn.
6. **Relative time.** "expires in 3 days", "in 2 weeks", "in 5 months", "expired 2 days ago". Never a calendar date.

## Recipe cards (the carousel)

- Front: the existing text keeps its place (label, title, source and card code, "Uses up ..." line). Behind the text sits the recipe's dish photo, under a dark scrim so the text stays readable, or a coloured placeholder when it has none; seeing the food is meant to make committing to a meal easier than fast food. No ingredient tags, no buttons, no heart.
- Expanded: ingredients in a table, grouped by where they are stored, fridge first, then cupboard, then missing. Steps come later.
- Portions: above the table, a row of four buttons showing one to four person icons (owner asked 2026-12-20). Amounts follow the chosen box size; a size the recipe does not print is greyed out, never scaled. The choice is remembered on that device (`kitchen.serves`) and applies to every recipe; a recipe without that size shows its nearest printed size.
- Nutrition per person: a table under the ingredients (energy, fat, saturates, carbohydrate, sugars, fibre, protein, salt), one column per printed variant (as printed, with a swap). When the chosen size has no nutrition printed, the nearest printed size is shown, labelled "As printed for N people".
- Context: thumbs up (like) · **check (eaten, primary)** · thumbs down (dislike). When ingredients are missing the primary becomes **cart (add the missing items to the shopping list)**.
- Craving flag: on the expanded card only, a flag button at the right-hand end of the action row (owner's spec, 2026-12-20). Tapping it means "I quite fancy this soon"; on, it turns green like a liked thumbs up (a toggle that is on), off it is neutral. It clears when the recipe is eaten, when tapped off, or quietly after 14 days. No words, no badge on the front.
- Like and dislike are one opinion per recipe (`recipes.opinion`: none, liked, disliked); each button toggles its own state off again. A disliked recipe is never suggested in the carousel unless a plan puts it there. There is no "not today": it was never part of the card language.
- After eaten: the card flips to its expanded side with the ingredient table in tick-off mode, to mark what got used up.
- Shopping list: mirrored to the Home Assistant to-do list. Cart adds each missing food with its printed amount for the smallest box size; ticking it in the shop marks it bought; logging it into the fridge or cupboard takes it off the list. Anything left on the list after unpacking was missed or never logged, and stays.

## Recipe cards (the Recipes view)

- Every recipe, three to a row (one on phones), in the hero card's look: coloured block behind the text, label ("Tonight", "One you like"), title, source and card code, and at the foot "Everything in" or "Missing ...". Long titles grow the card instead of being cut.
- Expanded: the same ingredient table as a hero card.
- Context: thumbs up (like) · **chef hat (cook tonight, primary)** · thumbs down (dislike). Same rule as the hero: when ingredients are missing the primary becomes **cart**, never cook tonight. Cook tonight from the hold menu brings the card to the front of the stack and scrolls up to it; from an open card it refreshes in place and the page stays put. Once a recipe is tonight's, its context becomes the hero card's (eaten, or cart when something is missing).

## Ingredient cards (the Pantry view)

- One card per ingredient, packs merged (three cheddars = one card, soonest expiry shown).
- Front: coloured block as the image, name, quantity, relative expiry.
- Expanded: the recipes that need it, then each pack with its amount, where it is and its expiry.
- Context, in date: bin · **check (used up, primary)** · opened box (opened). Expired: **bin (binned, primary)**.
- A search box above the grid filters cards as you type. Grid sorted A to Z: expiry is not this view's job. The view's purpose: tap to see recipes that need it, search to see how much is in stock.

## Warnings (out of date)

- A round red hazard button sits at the bottom right of the viewport, in front of everything, with a badge counting the warnings. Hidden when there are none. Today a warning means food that is out of date; other kinds can join later.
- One warning per ingredient, date and place: halloumi that expired last week and 3 halloumi that expired last night are two tiles, never one.
- Tap the hazard: a panel grows out of it in a circle until it fills the whole screen (no margin), with the round X top right. Escape closes it too. On phones the X sits on a solid bar so content scrolls under it. The same full-screen panel (`web/js/cards/sheet.js`) is used by the + button. While an expanded card or any panel is open, both corner buttons fade out and cannot be tapped.
- The panel is a grid of tiles. Each says what it is, how many and where ("3 in the fridge") and the expiry as a date so the pack can be found ("Expired 12 Dec", year only when it is not this year; "Gone off, no date" for undated items marked off).
- No "use this week" list anywhere. The hero already rescues food that recipes use, and food no recipe uses (the owner's example: milk kept for their mum's tea) doesn't matter until it reaches its use by, when it becomes a warning. Don't add an early warning for it.
- Tapping a tile does nothing: no ingredient card. Its only job is to say something is out of date.
- Hold: one option, trash (primary). Tapping it turns the circle into a count starting at 1, with a green tick beside it. Each tap on the count adds one, up to how many are out of date in that warning. The tick bins that many; the panel stays open and refreshes. Tapping off the buttons cancels.
- Built in `web/js/views/warnings.js` over `GET /api/warnings` (`kitchen/warnings.py`).
