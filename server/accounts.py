"""The SQL for people, wristbands and each person's tasks. Every value goes in through a ? placeholder (Week 7,
deck s2-w7-d4), and every task query names the signed-in person: WHERE user_id = ? (deck s2-w8-d4, recall whose-tasks).

Each function below takes an open connection, db, from open_db(). A connection stays inside the route (or tool)
that opened it, and is closed there: sqlite3 refuses to cross threads, and FastAPI runs routes on other threads
(Week 7, m3).
"""
import math
import os
import secrets
import time
from datetime import datetime, timezone

import friday_db   # your Week 7 module, copied into the top folder of this repo (README, step 1)


def open_db():
    """A fresh connection to FRIDAY's database, migrated to the newest version. Close it when you're done.

    The file is FRIDAY_DB when that variable is set (the tests use a temporary file), else friday.db.
    """
    db = friday_db.connect(os.environ.get("FRIDAY_DB", "friday.db"))
    friday_db.migrate(db)
    return db


def add_user(db, name, password_hash):
    """The new person's id, or None when someone already has that name."""
    try:
        with db:
            cur = db.execute("INSERT INTO users (name, password_hash) VALUES (?, ?) RETURNING id", (name, password_hash))
            return cur.fetchone()[0]
    except db.IntegrityError:  # the UNIQUE rule on users.name said no
        return None


def find_user(db, name):
    """(id, name, password_hash), or None when nobody has that name."""
    return db.execute("SELECT id, name, password_hash FROM users WHERE name = ?", (name,)).fetchone()


def add_session(db, token, user_id, days):
    with db:
        db.execute("INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
                   (token, user_id, time.time() + days * 86400))


def session_user(db, token):
    """(id, name) of the wristband's owner, or None when the token is unknown or has expired."""
    return db.execute(
        "SELECT users.id, users.name FROM sessions JOIN users ON users.id = sessions.user_id "
        "WHERE sessions.token = ? AND sessions.expires_at > ?", (token, time.time())).fetchone()


def end_session(db, token):
    with db:
        db.execute("DELETE FROM sessions WHERE token = ?", (token,))


def task_dict(row):
    task = {"id": row[0], "title": row[1], "done": bool(row[2])}
    if row[3]:
        task["due"] = row[3]
    if row[4]:
        task["repeats"] = row[4]
    return task


def add_task(db, user_id, title, due=None, repeats=None):
    with db:
        cur = db.execute("INSERT INTO tasks (title, done, user_id, due, repeats) VALUES (?, 0, ?, ?, ?) RETURNING id",
                         (title, user_id, due, repeats))
        task_id = cur.fetchone()[0]
    return task_dict((task_id, title, 0, due, repeats))


def list_tasks(db, user_id):
    """Only this person's tasks. The worked example for TODO 5 below."""
    rows = db.execute("SELECT id, title, done, due, repeats FROM tasks WHERE user_id = ? ORDER BY id",
                      (user_id,)).fetchall()
    return [task_dict(r) for r in rows]


def finish_task(db, user_id, task_id):
    """Marks one of this person's tasks done and returns it, or returns None when it isn't theirs or doesn't exist."""
    # TODO 5 (deck s2-w8-d4, recall whose-tasks; deck s2-w7-d5, lab double-booking for rowcount):
    #   one UPDATE that names both the task and its owner, so another person's task simply isn't found:
    #       UPDATE tasks SET done = 1 WHERE id = ? AND user_id = ?
    #   Run it inside `with db:`. cur.rowcount is 0 when no row matched: return None then.
    #   Otherwise return {"id": task_id, "done": True}.
    with db:
        cur = db.execute("UPDATE tasks SET done = 1 WHERE id = ? AND user_id = ?", (task_id, user_id))
    if cur.rowcount == 0:
        return None
    return {"id": task_id, "done": True}


# ------------------------------------------------------------------ the door's limits (week 19)

# plan -> (bucket size, seconds for one token to come back, chats a day)
PLANS = {"friend": (10, 30, 20), "verifier": (30, 30, 5)}
DAY = 86400


def _by_plan(column):
    """SQL that picks a number by the row's plan. The numbers are ours, from PLANS, never from a user."""
    return f"(CASE WHEN plan = 'verifier' THEN {PLANS['verifier'][column]} ELSE {PLANS['friend'][column]} END)"


# The bucket as it is right now: what was left, plus what has come back since, never more than its size.
# CASE, because SQLite and Postgres don't share a name for "the smaller of two numbers".
REFILLED = f"(tokens + (? - last_refill) / (1.0 * {_by_plan(1)}))"
FILLED = f"(CASE WHEN {REFILLED} > {_by_plan(0)} THEN {_by_plan(0)} ELSE {REFILLED} END)"


def verifier_user(db, name):
    """(id, name) of this verifier account, created the first time it knocks."""
    with db:
        # "00$locked" matches no password, so nobody can sign in to this account through /api/login.
        db.execute("INSERT INTO users (name, password_hash, plan, daily_limit) VALUES (?, '00$locked', 'verifier', ?) "
                   "ON CONFLICT (name) DO NOTHING", (name, PLANS["verifier"][2]))
    return find_user(db, name)[:2]


def usage(db, user_id, now):
    """(plan, chats used today, today's limit). A count left over from an earlier day reads as 0."""
    plan, used, day, limit = db.execute("SELECT plan, used_today, used_day, daily_limit FROM users WHERE id = ?",
                                        (user_id,)).fetchone()
    return plan, (used if day == int(now // DAY) else 0), limit


def take_token(db, user_id, now):
    """Takes one token from the bucket. Returns None when there was one, else (why not, seconds to wait).

    The check and the spending are ONE UPDATE, so requests arriving together can't all slip through."""
    with db:
        cur = db.execute(f"UPDATE users SET tokens = {FILLED} - 1, last_refill = ? "
                         f"WHERE id = ? AND {FILLED} >= 1 RETURNING id",
                         (now, now, now, user_id, now, now))
        has_token = cur.fetchone() is not None
    if has_token:
        return None
    tokens, plan = db.execute(f"SELECT {FILLED}, plan FROM users WHERE id = ?", (now, now, user_id)).fetchone()
    return "too many messages, slow down", max(1, math.ceil((1 - tokens) * PLANS[plan][1]))


def spend_chat(db, user_id, now):
    """Takes a bucket token, then counts the chat. Returns None when it may go ahead, else (why not, seconds to wait).

    Every request takes a token, also one the daily limit then refuses, so hammering the door empties the bucket."""
    refused = take_token(db, user_id, now)
    if refused:
        return refused
    today = int(now // DAY)
    with db:
        cur = db.execute(
            "UPDATE users SET used_today = CASE WHEN used_day = ? THEN used_today + 1 ELSE 1 END, used_day = ? "
            "WHERE id = ? AND (CASE WHEN used_day = ? THEN used_today ELSE 0 END) < daily_limit RETURNING id",
            (today, today, user_id, today))
        counted = cur.fetchone() is not None
    if not counted:
        plan = db.execute("SELECT plan FROM users WHERE id = ?", (user_id,)).fetchone()[0]
        # The checker waits out Retry-After, 30 seconds at most, so a verifier is never told longer than one refill,
        # though its daily count only starts again at midnight UTC. A friend is told the real wait.
        return "daily limit reached", PLANS[plan][1] if plan == "verifier" else math.ceil(DAY - now % DAY)
    return None


def refund_chat(db, user_id, now):
    """Gives back a counted chat that FRIDAY never answered."""
    with db:
        db.execute("UPDATE users SET used_today = used_today - 1 WHERE id = ? AND used_day = ? AND used_today > 0",
                   (user_id, int(now // DAY)))


def log_chat(db, user_id, now):
    """The meter: one row for each answered chat."""
    with db:
        db.execute("INSERT INTO usage_log (user_id, at) VALUES (?, ?)", (user_id, now))


# ------------------------------------------------------------------ feedback: only ever your own

def add_feedback(db, user_id, text, message_id=None):
    feedback_id = secrets.token_hex(8)
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with db:
        db.execute("INSERT INTO feedback (id, user_id, text, message_id, created_at) VALUES (?, ?, ?, ?, ?)",
                   (feedback_id, user_id, text, message_id, created))
    return feedback_id


def get_feedback(db, user_id, feedback_id):
    """This person's feedback, or None when it isn't theirs or doesn't exist."""
    row = db.execute("SELECT id, text, created_at FROM feedback WHERE id = ? AND user_id = ?",
                     (feedback_id, user_id)).fetchone()
    return None if row is None else {"id": row[0], "text": row[1], "created_at": row[2]}
