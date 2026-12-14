-- Week 19: what friends tell us. id is random text, so nobody can guess another person's.
CREATE TABLE feedback (
    id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    text TEXT NOT NULL,
    message_id TEXT,
    created_at TEXT NOT NULL
)
