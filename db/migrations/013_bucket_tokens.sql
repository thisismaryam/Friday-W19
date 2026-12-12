-- Week 19, the door: how many chats are left in this person's token bucket.
ALTER TABLE users ADD COLUMN tokens REAL NOT NULL DEFAULT 5
