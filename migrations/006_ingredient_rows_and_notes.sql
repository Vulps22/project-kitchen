DROP VIEW what_can_i_cook;

CREATE TABLE recipe_ingredients_rows (
  id INTEGER PRIMARY KEY,
  recipe_id INTEGER NOT NULL REFERENCES recipes (id),
  ingredient_id INTEGER NOT NULL REFERENCES ingredients (id),
  alternative_to INTEGER REFERENCES recipe_ingredients_rows (id),
  pantry INTEGER NOT NULL DEFAULT 0 CHECK (pantry IN (0, 1)),
  notes TEXT
);

INSERT INTO recipe_ingredients_rows (recipe_id, ingredient_id)
SELECT recipe_id, ingredient_id FROM recipe_ingredients
ORDER BY recipe_id, alternative_to IS NOT NULL, ingredient_id;

UPDATE recipe_ingredients_rows AS r
SET alternative_to = (
  SELECT d.id FROM recipe_ingredients old
  JOIN recipe_ingredients_rows d ON d.recipe_id = old.recipe_id AND d.ingredient_id = old.alternative_to
  WHERE old.recipe_id = r.recipe_id AND old.ingredient_id = r.ingredient_id);

CREATE TABLE recipe_amounts_rows (
  recipe_ingredient_id INTEGER NOT NULL REFERENCES recipe_ingredients_rows (id) ON DELETE CASCADE,
  serves INTEGER NOT NULL CHECK (serves > 0),
  printed TEXT NOT NULL,
  count REAL CHECK (count IS NULL OR count > 0),
  size REAL CHECK (size IS NULL OR size > 0),
  unit TEXT,
  estimated INTEGER NOT NULL DEFAULT 0 CHECK (estimated IN (0, 1)),
  notes TEXT,
  PRIMARY KEY (recipe_ingredient_id, serves)
);

INSERT INTO recipe_amounts_rows (recipe_ingredient_id, serves, printed, count, size, unit, estimated)
SELECT r.id, a.serves, a.printed, a.count, a.size, a.unit, a.estimated
FROM recipe_amounts a
JOIN recipe_ingredients_rows r ON r.recipe_id = a.recipe_id AND r.ingredient_id = a.ingredient_id;

DROP TABLE recipe_amounts;
DROP TABLE recipe_ingredients;
ALTER TABLE recipe_ingredients_rows RENAME TO recipe_ingredients;
ALTER TABLE recipe_amounts_rows RENAME TO recipe_amounts;

CREATE INDEX recipe_ingredients_recipe ON recipe_ingredients (recipe_id);
CREATE INDEX recipe_ingredients_ingredient ON recipe_ingredients (ingredient_id);

CREATE TRIGGER recipe_ingredients_alternative_insert BEFORE INSERT ON recipe_ingredients
WHEN NEW.alternative_to IS NOT NULL AND NOT EXISTS (
  SELECT 1 FROM recipe_ingredients d
  WHERE d.id = NEW.alternative_to AND d.recipe_id = NEW.recipe_id AND d.alternative_to IS NULL)
BEGIN SELECT RAISE(ABORT, 'alternative_to must be a default ingredient row in the same recipe'); END;

CREATE TRIGGER recipe_ingredients_alternative_update BEFORE UPDATE OF alternative_to, recipe_id ON recipe_ingredients
WHEN NEW.alternative_to IS NOT NULL AND (NEW.alternative_to = NEW.id OR NOT EXISTS (
  SELECT 1 FROM recipe_ingredients d
  WHERE d.id = NEW.alternative_to AND d.recipe_id = NEW.recipe_id AND d.alternative_to IS NULL))
BEGIN SELECT RAISE(ABORT, 'alternative_to must be a default ingredient row in the same recipe'); END;

CREATE VIEW what_can_i_cook AS
WITH slots AS (
  SELECT ri.recipe_id, COALESCE(ri.alternative_to, ri.id) AS slot,
    MAX(EXISTS(SELECT 1 FROM stock_status s WHERE s.ingredient_id = ri.ingredient_id AND s.status != 'off')) AS have,
    GROUP_CONCAT(i.name, ' or ') AS options
  FROM recipe_ingredients ri JOIN ingredients i ON i.id = ri.ingredient_id
  GROUP BY ri.recipe_id, slot),
needs AS (SELECT DISTINCT recipe_id, options, have FROM slots)
SELECT r.id AS recipe_id, r.name AS recipe, r.source, r.card_code, COUNT(*) AS needed, SUM(n.have) AS have,
  GROUP_CONCAT(CASE WHEN n.have = 0 THEN n.options END, ', ') AS missing
FROM recipes r JOIN needs n ON n.recipe_id = r.id
GROUP BY r.id;

ALTER TABLE recipes ADD COLUMN notes TEXT;
ALTER TABLE ingredients ADD COLUMN notes TEXT;
ALTER TABLE meals ADD COLUMN notes TEXT;
ALTER TABLE shopping_list ADD COLUMN notes TEXT;

CREATE TRIGGER ingredients_lowercase_insert AFTER INSERT ON ingredients
WHEN NEW.name <> lower(NEW.name)
BEGIN
  UPDATE ingredients SET name = lower(NEW.name) WHERE id = NEW.id;
END;

CREATE TRIGGER ingredients_lowercase_update AFTER UPDATE OF name ON ingredients
WHEN NEW.name <> lower(NEW.name)
BEGIN
  UPDATE ingredients SET name = lower(NEW.name) WHERE id = NEW.id;
END;
