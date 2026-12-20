ALTER TABLE shopping_list ADD COLUMN amount TEXT;
ALTER TABLE shopping_list ADD COLUMN ha_uid TEXT;
ALTER TABLE shopping_list ADD COLUMN stored_at TEXT;
ALTER TABLE shopping_list ADD COLUMN dropped_at TEXT;

DROP INDEX shopping_list_open_item;
CREATE UNIQUE INDEX shopping_list_open_item ON shopping_list(ingredient_id)
  WHERE done_at IS NULL AND stored_at IS NULL AND dropped_at IS NULL;

CREATE TRIGGER stock_stores_shopping AFTER INSERT ON stock WHEN NEW.ingredient_id IS NOT NULL
BEGIN
  UPDATE shopping_list
  SET stored_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now'),
      done_at = COALESCE(done_at, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
  WHERE stored_at IS NULL AND dropped_at IS NULL
    AND ingredient_id IN (SELECT ingredient_id FROM counts_for WHERE stocked_id = NEW.ingredient_id);
END;
