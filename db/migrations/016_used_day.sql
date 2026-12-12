-- Which day used_today counts, as days since 1970 (UTC). On a new day the count starts again.
ALTER TABLE users ADD COLUMN used_day INTEGER NOT NULL DEFAULT 0
