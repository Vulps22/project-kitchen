ALTER TABLE plans ADD COLUMN ordered INTEGER NOT NULL DEFAULT 0 CHECK (ordered IN (0, 1));

UPDATE plans SET ordered = 1 WHERE mode = 'full';
