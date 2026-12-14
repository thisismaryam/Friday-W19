> This project deploys to Railway: follow [docs/railway-setup.md](docs/railway-setup.md). The Render notes below are the course's original kit.

# FRIDAY's road kit (week 19)

Everything a change needs to travel from a commit to your live FRIDAY: tests, one build, staging, then production,
and a way back. Copy these files into your Project 5 repo, next to your FRIDAY code and your week 18 Dockerfile:

- `.github/workflows/deploy.yml`: the road. Jobs `test`, then `staging`, then `production`.
- `.github/workflows/rollback.yml`: the way back, started by hand from the Actions tab.
- `scripts/build_and_push.sh`: builds the image once and pushes it to `ghcr.io`.
- `scripts/preflight.py`, `scripts/deploy.py`, `scripts/check_health.py`: the steps each deploy job runs.
- `friday/health.py`: the answer for `GET /health`.
- `friday/db.py`: week 16's database switch, ready to use: SQLite on your laptop and in tests, Postgres when `DATABASE_URL` is set.
- `settings.required`: every setting FRIDAY reads. The preflight checks the host has each one.
- `docs/deploys.md`: where you write down what ran where.
- `tests/test_road.py`: red until the TODOs are done.
- `tests/test_db.py`: green from the start, until it finds SQLite-only code of yours that Postgres would refuse.

The setup guide, `/tools/deploy-setup.html` on Converge, has every click: the two GitHub environments, the registry,
the two hosts, and the first run.

## 1. Fill in the TODOs

Each TODO says which lesson teaches it. Run the tests after each one:

```
python -m pytest tests/test_road.py
```

1. `friday/health.py`: what `/health` answers. Then serve it from your app's `GET /health`.
2. `scripts/preflight.py`: which settings are missing.
3. `scripts/deploy.py`: the request that runs one exact image on your host.
4. `scripts/check_health.py`: when the new box is really live.
5. Your `Dockerfile` (step 2 below).

## 2. Two lines in your Dockerfile

Right after `FROM`, so the image carries the commit it was built from:

```
ARG GIT_SHA=unknown
ENV FRIDAY_VERSION=$GIT_SHA
```

`build_and_push.sh` passes `--build-arg GIT_SHA=<this commit>`. A commit is not a secret, so it is fine in the image.

A free host tells your app which port to listen on in a setting called `PORT`. Start the server on it, falling back
to 8000 on your laptop, for example (the shell form of CMD, so `${PORT}` is read when the box starts):

```
CMD uvicorn friday.app:app --host 0.0.0.0 --port ${PORT:-8000}
```

## 3. Your friends' data, outside the box

A free host's disk is wiped every time the service sleeps, restarts or redeploys, so your friends' accounts, sessions,
buckets and daily counts live in a free Postgres instead: one for staging and one for production, each set as
`DATABASE_URL` on its own host (the setup guide, step 5). `settings.required` already lists `DATABASE_URL`, so the
preflight stops a deploy to a host that has none.

1. Add `psycopg[binary]==3.3.6` to your `requirements.txt` (the driver, week 7).
2. Where your code opens the database, write `from friday.db import connect, migrate`, then `connect("friday.db")`
   instead of `sqlite3.connect(...)`, and `migrate(db, "db/migrations")` instead of your `PRAGMA user_version` ladder.
3. Run `python -m pytest tests/test_db.py`. It names every line that still speaks SQLite only, with the fix:
   `RETURNING id` for `cursor.lastrowid`, `ON CONFLICT ... DO NOTHING` for `INSERT OR IGNORE`, and
   `db.IntegrityError` (your connection's own) for `sqlite3.IntegrityError`. Keep writing `?`: `db.py` swaps it for Postgres' `%s`.

Your laptop and the tests keep using a SQLite file. If your old `friday.db` came from week 7's ladder, `migrate()`
carries on from its `PRAGMA user_version`.

## 4. Ship

Push to `main`. Watch the run on the Actions tab: `test`, then `staging`, then `production`. Each deploy job's
summary prints the image it ran: copy both lines into `docs/deploys.md`. Production's `/health` now shows that commit.

## 5. The way back

Actions tab, `rollback`, Run workflow. Paste the `sha256:` digest and the commit of the last good deploy from
`docs/deploys.md`. No build: the old image is still in the registry. Afterwards, ship your fix down the road again.
