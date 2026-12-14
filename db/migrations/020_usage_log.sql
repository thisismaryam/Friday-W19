-- Week 19, the meter: one row per answered chat, so we can count who used FRIDAY on which day.
CREATE TABLE usage_log (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    at REAL NOT NULL
)
