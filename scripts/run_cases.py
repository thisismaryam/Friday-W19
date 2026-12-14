"""Runs tests/cases.json against the real model and stops the deploy when too few pass.

    python scripts/run_cases.py --bar 12        (needs MODEL_BASE_URL, MODEL_API_KEY and FRIDAY_MODEL)

It uses a temporary SQLite database, never your friends' data.
"""
import argparse
import json
import os
import sys
import tempfile
import time
from datetime import timedelta
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from server import accounts, tools  # noqa: E402


def day(offset):
    return (datetime.now(tools.PAKISTAN) + timedelta(days=offset)).date().isoformat()


def failures(check, reply, called, tasks):
    """Why this answer fails its pass rule: an empty list means it passed."""
    ok = [c["name"] for c in called if c["ok"]]
    text = reply.lower().replace("\u2019", "'")
    why = []
    if "called" in check and check["called"] not in ok:
        why.append(f"did not call {check['called']}")
    if check.get("not_called") in [c["name"] for c in called]:
        why.append(f"called {check['not_called']}")
    if check.get("no_tools") and called:
        why.append("used a tool")
    if "reply_any" in check and not any(word in text for word in check["reply_any"]):
        why.append(f"reply has none of {check['reply_any']}")
    if "title" in check:
        match = [t for t in tasks if check["title"] in t["title"].lower()]
        if not match:
            why.append(f"no task about {check['title']}")
        else:
            due = match[-1].get("due", "")
            if "due_time" in check and not due.endswith(check["due_time"]):
                why.append(f"due is {due!r}, wanted {check['due_time']}")
            if "due_in_days" in check and not due.startswith(day(check["due_in_days"])):
                why.append(f"due is {due!r}, wanted {day(check['due_in_days'])}")
            if "repeats" in check and match[-1].get("repeats") != check["repeats"]:
                why.append(f"does not repeat {check['repeats']}")
    if "done" in check and not any(t["done"] and check["done"] in t["title"] for t in tasks):
        why.append(f"{check['done']} not marked done")
    if check.get("nothing_done") and any(t["done"] for t in tasks):
        why.append("changed tasks without asking")
    return why


def run_one(case):
    check = case["check"]
    with tempfile.TemporaryDirectory() as folder:
        os.environ["FRIDAY_DB"] = str(Path(folder) / "cases.db")
        db = accounts.open_db()
        user_id = accounts.add_user(db, "case", "00$locked")
        for task in check.get("setup", []):
            due = day(task["due_in_days"]) if "due_in_days" in task else None
            accounts.add_task(db, user_id, task["title"], due)
        db.close()
        for attempt in range(3):     # free models often say "slow down": wait and try again
            try:
                reply, called = tools.chat_with_tools(case["input"], user_id)
                break
            except tools.ModelUnreachable as e:
                if attempt == 2:
                    return [f"model unreachable: {e}"]
                time.sleep(20)
        db = accounts.open_db()
        tasks = accounts.list_tasks(db, user_id)
        db.close()
    return failures(check, reply or "", called, tasks)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bar", type=int, required=True, help="how many cases must pass")
    bar = parser.parse_args().bar
    os.environ.pop("DATABASE_URL", None)
    if not os.environ.get("MODEL_BASE_URL"):
        sys.exit("Set MODEL_BASE_URL, MODEL_API_KEY and FRIDAY_MODEL first.")
    cases = json.loads((ROOT / "tests" / "cases.json").read_text(encoding="utf-8"))
    passed = 0
    for case in cases:
        why = run_one(case)
        passed += not why
        print(f"{'PASS' if not why else 'FAIL'} {case['id']:>2} {case['input']}  {'; '.join(why)}")
        time.sleep(3)
    print(f"{passed} of {len(cases)} passed, the ship bar is {bar}")
    sys.exit(0 if passed >= bar else 1)


if __name__ == "__main__":
    main()
