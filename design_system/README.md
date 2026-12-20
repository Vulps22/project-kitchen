# Kitchen design system

## Idea

A calm fridge door. One big answer to "what's for dinner", then a plain split of what's fine, what to use this week and what's past its date. The owner treats best before as use by and finds date worry stressful, so the page has to settle that worry, not add to it.

## Hierarchy

The page has one star: the "What's for tea?" carousel. Everything else is reference and sits below it, quieter. Design each new piece by asking what it is for and how loud it should be, not by fitting in as much as possible. The owner has ARFID and executive dysfunction: borrowing enticing patterns from social media (swipeable cards, hearts, a hook line per card) is wanted, as long as it stays calm.

## Carousel

Up to 10 recipe cards, in this order: one card per item about to go off (within 2 days; more recipes using the same item fall back to their normal place), tonight's plan, this week's plan, liked and everything in, liked and missing one, everything in, missing one. Disliked recipes are never suggested (planned ones still show); eaten today is hidden. Ranking lives in `kitchen/carousel.py`.

Each card front keeps the original tonight card's text (label, big title, source and card code, "Uses up ..." line) over a coloured image placeholder; actions live in the card language (`cards.md`). The cards are stacked like a cover flow: the front card at full size with a deep shadow, the next ones behind it on the right, smaller, dimmer and overlapping. The stack follows the finger 1:1 while dragging (0.6 of a card width per card) and snaps on release: past 30% or a quick flick moves on, otherwise it springs back; a long drag can move several cards. It loops both ways. No arrow buttons. Clicking a card behind or the arrow keys also bring one forward. At the top of the page the carousel fills the whole screen height (95% left the Pantry | Recipes switch peeking in on the Echo Show) and holds: a vertical drag must travel a third of the screen before the page unsticks and jumps to follow the finger; before that the carousel only stretches up a little (a quarter of the drag) and springs back. Sideways drags never scroll. Below the top, scrolling is normal (`web/js/scrollgate.js`). After 5 minutes without a touch the page scrolls to the top and the stack moves on every 7 seconds until the next touch. After Eaten, an "Eaten tonight" card goes to the front and flips open into its tick-off table.

## Card language

Every card on the page follows one language: tap to flip and expand, hold for icon-only context buttons, relative time, the dish photo or a coloured placeholder. See `cards.md`. Adding recipes (the blue + button bottom left and the photo flow) is in `add-recipe.md`; adding food by voice is in `add-stock.md`.

## Rules

- Tokens only: `web/tokens.css`. Dark only; the owner never uses light mode, so there is no mode switch.
- No header: no title, no date. The carousel is the first thing on screen (the Echo Show 8 in the kitchen showed it below the fold).
- Full screen: a round expand button in the top-right corner, never automatic. Tapping it puts the **outermost page** into full screen: inside Home Assistant that is the whole Home Assistant page, so Silk's address bar goes but the sidebar stays (the owner does not want "kitchen mode"). It hides while full screen (it follows the browser's full-screen state, so Escape or leaving any other way brings it back) and while a card or panel is open, so it never covers their close buttons. It lives in the shell page (`web/index.html` + `web/js/shell.js`), which embeds the app in a frame, so live reloads of the frame keep full screen and keep-awake running.
- Keep-awake: the same button starts `web/js/awake.js`, which loops `web/silence.wav` (the trick Echo Show owners use to stop Silk exiting) and resumes it when the page comes back into view; nothing plays until the button is pressed. Wake Lock is also requested where the browser allows it (https only).
- One spacing scale (`--space-1` to `--space-7`); radii `--radius-s/m/l`. No other pixel values for gaps or padding.
- Colour has meaning: green = tonight / everything in / the main action; amber = today or tomorrow / missing ingredient / something Claude was unsure of; red = past its date only; blue = adding something (the + button, "new" marks). Everything else is neutral ink.
- Time in words, relative: "expires in 3 days / 2 weeks / 5 months", "expired 2 days ago". Never a calendar date on cards.
- Layout: carousel full width at the top. Directly under the cards, a centred Pantry | Recipes | Plan segmented control switches the view below it. Pantry view: a search box over a grid of ingredient cards, A to Z (two columns on phones). Out-of-date food lives behind the hazard button (see `cards.md`, Warnings). Recipes view: a search box over every recipe as a card, A to Z, three to a row (one on phones). The search matches the recipe name or any of its ingredients ("garlic" shows every recipe with garlic). Plan view: see `plan.md`. Both search boxes keep their text and focus when the page refreshes live. Phones stack the panels.
- Segmented controls: joined buttons, no gap, one always selected; the selected one is filled and not clickable. Built by `web/js/views/segmented.js`.
- Motion: cards flip and expand on tap, context buttons pop in over a dimmed view, round buttons pop when pressed, tiles lift on hover. Nothing else moves. Reduced motion turns it all off.
- Hierarchy comes from depth and size (front card vs the stack), not from boxing every section the same way.

## Checking

Screenshots at 1914, 1280 (also 1280x660, the Echo Show 8 inside Silk) and 390 wide. Headless shell: `~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell --screenshot --virtual-time-budget=4000 --window-size=1914,1100`; dark needs `--blink-settings=preferredColorScheme=0`.

## Owner preferences

- Best before = use by, for peace of mind.
- 2026-12-18: "LLMs think evenly, no hierarchy." Wants priority, visual appeal and readability over showing everything. Working through the page one section at a time; carousel done first.
- 2026-12-18: rejected the flat carousel of new tinted cards. "THAT CARD": keep the original tonight card design as every recipe card, stacked cover-flow style with the front card overlapping the ones behind. Change only what is named; never redesign a piece the owner pointed at.
- 2026-12-18: the page-level Pantry | Recipes switch goes under the cards; the stock panel keeps its own Pantry | Fridge tabs. Don't merge or replace existing controls when adding a new one.
- 2026-12-19: thumbs down means dislike, never "not today". Build the card language exactly as named; don't carry older ideas into it.
- 2026-12-19: "VERTICAL TEXT IN A LIST" is the problem with the Pantry view, not the ordering. Lists of names are out; cards with images are in. Context buttons are icons only, never words or emoji. Image placeholders are plain coloured blocks for now; real images for ingredients and recipes come later.
- Local web dashboard first; Home Assistant dashboard and the Pi come later.
- Cheese is a safe food; balance salty and fatty meals across the week rather than cutting them (also in the `preferences` table).
