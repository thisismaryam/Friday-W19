"""Preflight (week 19, deck 5, and the lab "Case: the bad deploy"): stop a deploy when a setting FRIDAY needs is
missing on the host it is about to run on.

    python scripts/preflight.py

It reads the names FRIDAY needs from settings.required (one per line), asks the host which settings exist there,
and fails with the missing names. It also checks this job has what it needs to deploy at all.
Your values are never printed: only names.
"""
import json
import os
import sys
import urllib.request

DEPLOY_SETTINGS = ["RENDER_API_KEY", "RENDER_SERVICE_ID", "APP_URL"]   # what this GitHub environment must hold


def needed_settings(path="settings.required"):
    """The setting names in settings.required: one per line, # starts a comment."""
    names = []
    with open(path) as f:
        for line in f:
            name = line.split("#", 1)[0].strip()
            if name:
                names.append(name)
    return names


def missing_settings(needed, have):
    """The names in needed that are not in have, sorted, each once.

    needed is a list of names. have is any collection of the names that exist (a list, a set, or a dictionary's keys).
    """
    return sorted(set(needed) - set(have))


def host_settings(service_id, api_key, fetch=None):
    """The names of the settings set on one Render service (Render's API: GET /v1/services/{id}/env-vars)."""
    url = f"https://api.render.com/v1/services/{service_id}/env-vars?limit=100"
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + api_key, "Accept": "application/json"})
    if fetch is None:
        with urllib.request.urlopen(req, timeout=20) as r:
            rows = json.load(r)
    else:
        rows = fetch(req)
    return {row["envVar"]["key"] for row in rows}


def main():
    have_here = {k for k, v in os.environ.items() if v}
    gaps = missing_settings(DEPLOY_SETTINGS, have_here)
    if gaps:
        sys.exit("Preflight: this GitHub environment is missing " + ", ".join(gaps) + ". Add them in Settings, Environments (the setup guide shows where).")
    names = needed_settings()
    gaps = missing_settings(names, host_settings(os.environ["RENDER_SERVICE_ID"], os.environ["RENDER_API_KEY"]))
    if gaps:
        sys.exit("Preflight: the host is missing " + ", ".join(gaps) + ". Set them on the host, then run the deploy again. Nothing was deployed.")
    print("Preflight: all " + str(len(names)) + " settings FRIDAY needs exist on the host.")


if __name__ == "__main__":
    main()