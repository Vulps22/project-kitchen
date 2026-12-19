ALTER TABLE stock ADD COLUMN opened_at TEXT;

CREATE TABLE shopping_list (
  id INTEGER PRIMARY KEY,
  ingredient_id INTEGER NOT NULL REFERENCES ingredients(id),
  recipe_id INTEGER REFERENCES recipes(id),
  added_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
  done_at TEXT
);
CREATE UNIQUE INDEX shopping_list_open_item ON shopping_list(ingredient_id) WHERE done_at IS NULL;
