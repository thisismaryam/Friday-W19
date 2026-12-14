"""The meter: who used FRIDAY, on which day. Set DATABASE_URL to production's database first.

    python scripts/meter.py
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from server import accounts  # noqa: E402

db = accounts.open_db()
rows = db.execute("SELECT users.name, usage_log.at FROM usage_log JOIN users ON users.id = usage_log.user_id "
                  "WHERE users.plan = 'friend'").fetchall()
db.close()
days = {}
for name, at in rows:
    day = datetime.fromtimestamp(at, timezone(timedelta(hours=5))).date().isoformat()
    days.setdefault(day, {}).setdefault(name, 0)
    days[day][name] += 1
for day in sorted(days):
    print(day, ", ".join(f"{n}: {c}" for n, c in sorted(days[day].items())))
print(f"{len({n for d in days.values() for n in d})} friends over {len(days)} days")
