ALTER TABLE ingredients ADD COLUMN kind_of INTEGER REFERENCES ingredients (id) CHECK (kind_of IS NULL OR kind_of <> id);

CREATE TABLE ingredient_names (
  name TEXT PRIMARY KEY CHECK (name = lower(name) AND name <> ''),
  ingredient_id INTEGER NOT NULL REFERENCES ingredients (id) ON DELETE CASCADE,
  notes TEXT
);

CREATE INDEX ingredient_names_ingredient ON ingredient_names (ingredient_id);

CREATE VIEW counts_for AS
WITH RECURSIVE up (stocked_id, ingredient_id) AS (
  SELECT id, id FROM ingredients
  UNION
  SELECT up.stocked_id, i.kind_of FROM up JOIN ingredients i ON i.id = up.ingredient_id WHERE i.kind_of IS NOT NULL)
SELECT stocked_id, ingredient_id FROM up;

CREATE TRIGGER ingredients_kind_loop BEFORE UPDATE OF kind_of ON ingredients
WHEN NEW.kind_of IS NOT NULL AND EXISTS (SELECT 1 FROM counts_for WHERE stocked_id = NEW.kind_of AND ingredient_id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'kind_of would make a loop'); END;

DROP VIEW on_hand;
CREATE VIEW on_hand AS
SELECT c.ingredient_id FROM stock_status s JOIN counts_for c ON c.stocked_id = s.ingredient_id WHERE s.status != 'off'
UNION
SELECT id FROM ingredients WHERE always_in = 1;
