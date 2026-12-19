ALTER TABLE ingredients ADD COLUMN always_in INTEGER NOT NULL DEFAULT 0 CHECK (always_in IN (0, 1));

INSERT INTO ingredients (name, always_in) VALUES ('water', 1)
ON CONFLICT (name) DO UPDATE SET always_in = 1;

CREATE VIEW on_hand AS
SELECT ingredient_id FROM stock_status WHERE status != 'off'
UNION
SELECT id FROM ingredients WHERE always_in = 1;

DROP VIEW what_can_i_cook;

CREATE VIEW what_can_i_cook AS
WITH slots AS (
  SELECT ri.recipe_id, COALESCE(ri.alternative_to, ri.id) AS slot,
    MAX(EXISTS(SELECT 1 FROM on_hand h WHERE h.ingredient_id = ri.ingredient_id)) AS have,
    GROUP_CONCAT(i.name, ' or ') AS options
  FROM recipe_ingredients ri JOIN ingredients i ON i.id = ri.ingredient_id
  GROUP BY ri.recipe_id, slot),
needs AS (SELECT DISTINCT recipe_id, options, have FROM slots)
SELECT r.id AS recipe_id, r.name AS recipe, r.source, r.card_code, COUNT(*) AS needed, SUM(n.have) AS have,
  GROUP_CONCAT(CASE WHEN n.have = 0 THEN n.options END, ', ') AS missing
FROM recipes r JOIN needs n ON n.recipe_id = r.id
GROUP BY r.id;
