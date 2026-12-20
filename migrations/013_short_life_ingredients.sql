ALTER TABLE ingredients ADD COLUMN short_life INTEGER NOT NULL DEFAULT 0 CHECK (short_life IN (0, 1));

UPDATE ingredients SET short_life = 1 WHERE name IN (
  'beef mince', 'pork mince', 'pork & beef mince', 'chicken mince', 'chicken breast', 'chicken thigh',
  'pork sausage', 'sausage meat', 'bacon lardons',
  'baby leaf salad', 'rocket', 'little gem lettuce', 'spinach', 'slaw mix',
  'basil', 'coriander', 'mint', 'parsley', 'spring onion', 'fine green beans', 'green beans',
  'creme fraiche', 'soured cream', 'spinach & ricotta ravioli'
);

CREATE VIEW short_life_foods AS
WITH RECURSIVE up(ingredient_id, ancestor_id) AS (
  SELECT id, id FROM ingredients
  UNION
  SELECT up.ingredient_id, i.kind_of FROM up JOIN ingredients i ON i.id = up.ancestor_id WHERE i.kind_of IS NOT NULL
)
SELECT DISTINCT up.ingredient_id FROM up JOIN ingredients a ON a.id = up.ancestor_id WHERE a.short_life = 1;
