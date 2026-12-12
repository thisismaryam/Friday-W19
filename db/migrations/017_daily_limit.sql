-- This person's hard limit of chats a day.
ALTER TABLE users ADD COLUMN daily_limit INTEGER NOT NULL DEFAULT 20
