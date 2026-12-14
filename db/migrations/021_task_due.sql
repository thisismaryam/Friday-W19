-- When a task is due, as YYYY-MM-DD or YYYY-MM-DD HH:MM. NULL means no date.
ALTER TABLE tasks ADD COLUMN due TEXT
