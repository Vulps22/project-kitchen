ALTER TABLE recipes ADD COLUMN opinion TEXT NOT NULL DEFAULT 'none' CHECK (opinion IN ('none', 'liked', 'disliked'));
UPDATE recipes SET opinion = 'liked' WHERE liked = 1;
ALTER TABLE recipes DROP COLUMN liked;
