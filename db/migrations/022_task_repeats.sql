-- 'daily' or 'weekly' for a task that comes back. NULL means once.
ALTER TABLE tasks ADD COLUMN repeats TEXT
