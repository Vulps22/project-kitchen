CREATE TABLE recipe_amounts (
  recipe_id INTEGER NOT NULL,
  ingredient_id INTEGER NOT NULL,
  serves INTEGER NOT NULL CHECK (serves > 0),
  printed TEXT NOT NULL,
  count REAL CHECK (count IS NULL OR count > 0),
  size REAL CHECK (size IS NULL OR size > 0),
  unit TEXT,
  estimated INTEGER NOT NULL DEFAULT 0 CHECK (estimated IN (0, 1)),
  PRIMARY KEY (recipe_id, ingredient_id, serves),
  FOREIGN KEY (recipe_id, ingredient_id) REFERENCES recipe_ingredients (recipe_id, ingredient_id) ON DELETE CASCADE
);

INSERT INTO recipe_amounts (recipe_id, ingredient_id, serves, printed, estimated)
SELECT recipe_id, ingredient_id, 1, qty, 1 FROM recipe_ingredients WHERE qty IS NOT NULL;

ALTER TABLE recipe_ingredients DROP COLUMN qty;
ALTER TABLE recipe_ingredients DROP COLUMN amount_estimated;

CREATE TABLE recipe_nutrition_sized (
  recipe_id INTEGER NOT NULL REFERENCES recipes (id),
  variant TEXT NOT NULL DEFAULT 'standard',
  serves INTEGER NOT NULL CHECK (serves > 0),
  swap_ingredient_id INTEGER REFERENCES ingredients (id),
  serving_g REAL, energy_kj REAL, energy_kcal REAL, fat_g REAL, sat_fat_g REAL, carbs_g REAL,
  sugars_g REAL, fibre_g REAL, protein_g REAL, salt_g REAL, notes TEXT,
  PRIMARY KEY (recipe_id, variant, serves)
);

INSERT INTO recipe_nutrition_sized
  (recipe_id, variant, serves, swap_ingredient_id, serving_g, energy_kj, energy_kcal, fat_g, sat_fat_g, carbs_g,
   sugars_g, fibre_g, protein_g, salt_g, notes)
SELECT recipe_id, variant, 2, swap_ingredient_id, serving_g, energy_kj, energy_kcal, fat_g, sat_fat_g, carbs_g,
   sugars_g, fibre_g, protein_g, salt_g, notes
FROM recipe_nutrition;

DROP TABLE recipe_nutrition;
ALTER TABLE recipe_nutrition_sized RENAME TO recipe_nutrition;

ALTER TABLE recipes ADD COLUMN image TEXT;
