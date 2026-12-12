"""The health check on the road (week 19, deck 5): wait until the new box answers, and is the right one.

    python scripts/check_health.py https://friday-staging.example.com 1a2b3c4 staging

A real request to /health, again and again, until it reports this commit and this environment, or until time runs
out. The first request may take about a minute: a free host that was asleep wakes up first.
"""
import json
import sys
import time
import urllib.request


def is_live(body, commit, env):
    """True when a /health answer (a dictionary) says ok, is the right environment, and runs this commit.

    The version may be the full commit or its first 7 or more characters, so compare by the start of the commit.
    """
    return (
        body.get("ok") is True
        and body.get("env") == env
        and isinstance(body.get("version"), str)
        and len(body["version"]) >= 7
        and commit.startswith(body["version"])
    )


def get_json(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


def wait_until_live(base_url, commit, env, fetch=get_json, tries=60, pause=10):
    """Ask /health up to `tries` times, `pause` seconds apart. Returns the last answer when it is live, else None."""
    for n in range(tries):
        try:
            body = fetch(base_url.rstrip("/") + "/health")
        except Exception as e:  # asleep, starting, or the old box still answering: try again
            body = {"error": str(e)[:120]}
        if isinstance(body, dict) and is_live(body, commit, env):
            return body
        print(f"try {n + 1}: not yet ({body})")
        time.sleep(pause)
    return None


if __name__ == "__main__":
    url, commit, env = sys.argv[1], sys.argv[2], sys.argv[3]
    if wait_until_live(url, commit, env) is None:
        sys.exit(f"Health check failed: {url}/health never reported {env} at commit {commit[:7]}. Look at the host's logs, and roll back if production is hurt.")
    print(f"{env} is live at commit {commit[:7]}")