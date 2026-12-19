DROP VIEW what_can_i_cook;
DROP VIEW stock;

CREATE TABLE stock (
  id INTEGER PRIMARY KEY,
  place TEXT NOT NULL CHECK (place IN ('fridge', 'cupboard')),
  section TEXT NOT NULL DEFAULT 'main',
  item TEXT NOT NULL,
  ingredient_id INTEGER REFERENCES ingredients(id),
  qty TEXT,
  expires TEXT CHECK (expires IS NULL OR expires GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]'),
  date_label TEXT,
  notes TEXT,
  marked_off INTEGER NOT NULL DEFAULT 0 CHECK (marked_off IN (0, 1)),
  added_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TEMP TABLE parsed (place TEXT, old_id INTEGER, expires TEXT, marked_off INTEGER, notes TEXT);
INSERT INTO parsed VALUES
  ('cupboard', 1, '2026-12-18', 0, NULL),
  ('cupboard', 14, '2027-04-16', 0, NULL),
  ('cupboard', 15, '2027-04-30', 0, NULL),
  ('cupboard', 16, '2027-05-31', 0, NULL),
  ('cupboard', 17, '2027-05-31', 0, NULL),
  ('cupboard', 18, '2027-06-30', 0, NULL),
  ('cupboard', 19, '2027-06-30', 0, NULL),
  ('cupboard', 20, '2027-07-31', 0, NULL),
  ('cupboard', 21, '2027-07-31', 0, NULL),
  ('cupboard', 22, '2027-07-31', 0, NULL),
  ('cupboard', 23, '2027-07-31', 0, NULL),
  ('cupboard', 24, '2027-08-31', 0, NULL),
  ('cupboard', 25, '2027-09-30', 0, NULL),
  ('cupboard', 26, '2027-09-30', 0, NULL),
  ('cupboard', 27, '2027-10-31', 0, NULL),
  ('cupboard', 28, '2027-10-31', 0, NULL),
  ('cupboard', 29, '2027-11-30', 0, NULL),
  ('cupboard', 30, '2027-12-31', 0, NULL),
  ('cupboard', 31, '2028-05-31', 0, NULL),
  ('cupboard', 32, '2028-08-31', 0, NULL),
  ('fridge', 1, '2026-12-12', 0, ''),
  ('fridge', 2, NULL, 1, 'opened'),
  ('fridge', 3, '2026-12-15', 0, ''),
  ('fridge', 7, '2026-12-19', 0, NULL),
  ('fridge', 8, '2026-12-22', 0, NULL),
  ('fridge', 9, '2026-12-23', 0, NULL),
  ('fridge', 10, '2026-12-24', 0, NULL),
  ('fridge', 11, '2026-12-25', 0, NULL),
  ('fridge', 12, '2026-12-25', 0, NULL),
  ('fridge', 13, '2026-12-29', 0, NULL),
  ('fridge', 14, '2026-12-30', 0, NULL),
  ('fridge', 15, '2027-01-12', 0, NULL),
  ('fridge', 16, '2027-01-25', 0, NULL),
  ('fridge', 17, '2027-02-01', 0, NULL),
  ('fridge', 18, '2027-02-10', 0, NULL),
  ('fridge', 19, '2027-03-15', 0, NULL),
  ('fridge', 20, '2027-11-30', 0, NULL),
  ('fridge', 21, '2027-12-31', 0, NULL);

INSERT INTO stock (place, section, item, ingredient_id, qty, expires, date_label, notes, marked_off)
SELECT 'fridge', f.section, f.item, f.ingredient_id, f.qty, p.expires, NULLIF(TRIM(f.date), ''),
  CASE WHEN p.notes IS NULL THEN f.notes ELSE NULLIF(p.notes, '') END, COALESCE(p.marked_off, 0)
FROM fridge f LEFT JOIN parsed p ON p.place = 'fridge' AND p.old_id = f.id
ORDER BY f.id;

INSERT INTO stock (place, item, ingredient_id, qty, expires, date_label, notes, marked_off)
SELECT 'cupboard', c.item, c.ingredient_id, c.qty, p.expires, NULLIF(TRIM(c.date), ''),
  CASE WHEN p.notes IS NULL THEN c.notes ELSE NULLIF(p.notes, '') END, COALESCE(p.marked_off, 0)
FROM cupboard c LEFT JOIN parsed p ON p.place = 'cupboard' AND p.old_id = c.id
ORDER BY c.id;

DROP TABLE parsed;
DROP TABLE fridge;
DROP TABLE cupboard;

CREATE VIEW stock_status AS
SELECT s.*,
  CASE
    WHEN s.marked_off = 1 OR s.expires < date('now', 'localtime') THEN 'off'
    WHEN s.expires IS NULL THEN 'undated'
    ELSE 'ok'
  END AS status,
  CAST(julianday(s.expires) - julianday(date('now', 'localtime')) AS INTEGER) AS days_left
FROM stock s;

CREATE VIEW what_can_i_cook AS
WITH slots AS (
  SELECT ri.recipe_id, COALESCE(ri.alternative_to, ri.ingredient_id) AS slot,
    MAX(EXISTS(SELECT 1 FROM stock_status s WHERE s.ingredient_id = ri.ingredient_id AND s.status != 'off')) AS have,
    GROUP_CONCAT(i.name, ' or ') AS options
  FROM recipe_ingredients ri JOIN ingredients i ON i.id = ri.ingredient_id
  GROUP BY ri.recipe_id, slot)
SELECT r.id AS recipe_id, r.name AS recipe, r.source, r.card_code, COUNT(*) AS needed, SUM(sl.have) AS have,
  GROUP_CONCAT(CASE WHEN sl.have = 0 THEN sl.options END, ', ') AS missing
FROM recipes r JOIN slots sl ON sl.recipe_id = r.id
GROUP BY r.id;

CREATE TABLE meals (
  id INTEGER PRIMARY KEY,
  day TEXT NOT NULL CHECK (day GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]'),
  recipe_id INTEGER NOT NULL REFERENCES recipes(id),
  status TEXT NOT NULL CHECK (status IN ('planned', 'eaten', 'skipped')),
  source TEXT NOT NULL CHECK (source IN ('plan', 'suggested', 'picked')),
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE UNIQUE INDEX meals_one_planned_per_day ON meals(day) WHERE status = 'planned';
CREATE INDEX meals_day ON meals(day);
