CREATE TABLE interchangeable (
  a INTEGER NOT NULL REFERENCES ingredients (id) ON DELETE CASCADE,
  b INTEGER NOT NULL REFERENCES ingredients (id) ON DELETE CASCADE,
  notes TEXT,
  PRIMARY KEY (a, b),
  CHECK (a < b)
);

DROP VIEW counts_for;
CREATE VIEW counts_for AS
WITH RECURSIVE
  either (ingredient_id, other_id) AS (SELECT a, b FROM interchangeable UNION SELECT b, a FROM interchangeable),
  up (stocked_id, ingredient_id) AS (
    SELECT id, id FROM ingredients
    UNION
    SELECT up.stocked_id, i.kind_of FROM up JOIN ingredients i ON i.id = up.ingredient_id WHERE i.kind_of IS NOT NULL
    UNION
    SELECT up.stocked_id, e.other_id FROM up JOIN either e ON e.ingredient_id = up.ingredient_id)
SELECT stocked_id, ingredient_id FROM up;
