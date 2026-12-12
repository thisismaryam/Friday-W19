-- Week 19: which plan sets this person's limits, 'friend' or 'verifier'.
ALTER TABLE users ADD COLUMN plan TEXT NOT NULL DEFAULT 'friend'
