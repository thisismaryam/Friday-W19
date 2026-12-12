-- When the bucket was last spent from, in seconds. 0 means never, so a new person starts with a full bucket.
ALTER TABLE users ADD COLUMN last_refill REAL NOT NULL DEFAULT 0
