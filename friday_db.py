"""FRIDAY's memory: tasks and chats in one SQLite file, friday.db, that survives a restart.

Run the tests:   python -m pytest      (python3 -m pytest on a Mac or Linux)

Our checker calls these functions by name, on a database file of its own, so keep their names and inputs:
connect(path), migrate(db), add_task(db, title), list_tasks(db, done=None), add_chat(db),
add_message(db, chat_id, who, text), last_messages(db, chat_id, n=20). start_chat is a helper for your server.

Every value from a user travels through a ? placeholder, never glued in with an f-string, + or %.
connect() and migrate() hand over to friday/db.py (week 19): a SQLite file, or Postgres when DATABASE_URL is set.
"""
from pathlib import Path

from friday.db import connect as open_database
from friday.db import migrate as run_migrations

# The migrations folder, next to this file, so it works from any folder and in our checker's.
MIGRATIONS = Path(__file__).parent / "db" / "migrations"


def connect(path):
    """Opens the database and returns the connection: the file at path, or Postgres when DATABASE_URL is set."""
    return open_database(path)


def migrate(db):
    """Runs every db/migrations/*.sql file this database hasn't run yet, in number order, once each."""
    run_migrations(db, MIGRATIONS)


def add_task(db, title):
    """Saves a new task (not done yet) and returns its id."""
    with db:
        cursor = db.execute("INSERT INTO tasks (title) VALUES (?) RETURNING id", (title,))
        return cursor.fetchone()[0]


def list_tasks(db, done=None):
    """Every task, oldest first, as dicts like {"id": 1, "title": "buy milk", "done": False}.
    With done=True or done=False, only those tasks."""
    if done is None:
        rows = db.execute("SELECT id, title, done FROM tasks ORDER BY id").fetchall()
    else:
        rows = db.execute(
            "SELECT id, title, done FROM tasks WHERE done = ? ORDER BY id", (int(done),)
        ).fetchall()
    tasks = []
    for row in rows:
        tasks.append({"id": row[0], "title": row[1], "done": row[2] == 1})
    return tasks


def add_chat(db):
    """Starts a new chat and returns its id."""
    with db:
        cursor = db.execute("INSERT INTO chats DEFAULT VALUES RETURNING id")
        return cursor.fetchone()[0]


def add_message(db, chat_id, who, text):
    """Saves one message in a chat. who is who said it, for example "me" or "friday". Returns its id."""
    with db:
        cursor = db.execute(
            "INSERT INTO messages (chat_id, who, text) VALUES (?, ?, ?) RETURNING id", (chat_id, who, text)
        )
        return cursor.fetchone()[0]


def last_messages(db, chat_id, n=20):
    """The last n messages of one chat, oldest first, as dicts like {"who": "me", "text": "hi", "at": "..."}."""
    rows = db.execute(
        "SELECT who, text, created_at FROM messages WHERE chat_id = ? ORDER BY id DESC LIMIT ?",
        (chat_id, n),
    ).fetchall()
    rows.reverse()
    messages = []
    for row in rows:
        messages.append({"who": row[0], "text": row[1], "at": row[2]})
    return messages


def start_chat(db, who, text):
    """Starts a chat with its first message, both saved or neither (one transaction). Returns the chat's id."""
    with db:
        cursor = db.execute("INSERT INTO chats DEFAULT VALUES RETURNING id")
        chat_id = cursor.fetchone()[0]
        db.execute(
            "INSERT INTO messages (chat_id, who, text) VALUES (?, ?, ?)", (chat_id, who, text)
        )
        return chat_id