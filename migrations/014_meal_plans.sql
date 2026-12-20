CREATE TABLE plans (
  id INTEGER PRIMARY KEY,
  week_start TEXT NOT NULL CHECK (week_start GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]'),
  mode TEXT NOT NULL CHECK (mode IN ('full', 'light')),
  reason TEXT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
  notes TEXT
);
CREATE INDEX plans_week ON plans(week_start);

ALTER TABLE meals ADD COLUMN plan_id INTEGER REFERENCES plans(id);
ALTER TABLE meals ADD COLUMN outcome TEXT CHECK (outcome IN ('eaten', 'skipped', 'swapped', 'replaced'));
ALTER TABLE shopping_list ADD COLUMN plan_id INTEGER REFERENCES plans(id);

DROP INDEX meals_one_planned_per_day;

UPDATE meals SET status = 'planned', outcome = 'skipped' WHERE status = 'skipped';
UPDATE meals SET status = 'planned', outcome = 'eaten' WHERE status = 'eaten' AND source != 'suggested';
INSERT INTO meals (day, recipe_id, status, source, updated_at, notes)
SELECT day, recipe_id, 'eaten', source, updated_at, notes FROM meals WHERE outcome = 'eaten';

CREATE UNIQUE INDEX meals_one_planned_per_day ON meals(day) WHERE status = 'planned' AND outcome IS NULL;

ALTER TABLE preferences ADD COLUMN notes TEXT;
UPDATE preferences SET note = 'Cheese, including halloumi and mozzarella, is a much-loved safe food: keep cheesy meals heavy in the mix and balance around them (lighter sides, portions, the rest of the week). Never plan it out.'
WHERE category = 'food_preference' AND topic = 'cheese';
INSERT INTO preferences (category, topic, note)
VALUES ('exclusion', 'blue cheese', 'Never recommend a recipe containing blue cheese, under any circumstances.');
