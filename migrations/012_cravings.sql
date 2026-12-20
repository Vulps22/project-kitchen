CREATE TABLE cravings (
  id INTEGER PRIMARY KEY,
  recipe_id INTEGER NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
  flagged_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
  planned_day TEXT CHECK (planned_day IS NULL OR planned_day GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]'),
  cleared_at TEXT,
  cleared_by TEXT CHECK (cleared_by IN ('cooked', 'unflagged', 'expired')),
  notes TEXT,
  CHECK ((cleared_at IS NULL) = (cleared_by IS NULL))
);
CREATE UNIQUE INDEX cravings_open ON cravings(recipe_id) WHERE cleared_at IS NULL;

CREATE TRIGGER meals_eaten_clears_craving AFTER INSERT ON meals WHEN NEW.status = 'eaten'
BEGIN
  UPDATE cravings SET cleared_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now'), cleared_by = 'cooked'
  WHERE recipe_id = NEW.recipe_id AND cleared_at IS NULL;
END;

CREATE TRIGGER meals_eaten_update_clears_craving AFTER UPDATE OF status ON meals WHEN NEW.status = 'eaten'
BEGIN
  UPDATE cravings SET cleared_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now'), cleared_by = 'cooked'
  WHERE recipe_id = NEW.recipe_id AND cleared_at IS NULL;
END;
