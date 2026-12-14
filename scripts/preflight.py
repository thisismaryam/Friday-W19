"""Preflight (week 19, deck 5, and the lab "Case: the bad deploy"): stop a deploy when a setting FRIDAY needs is
missing on the host it is about to run on.

    python scripts/preflight.py

It reads the names FRIDAY needs from settings.required (one per line), asks the host which settings exist there,
and fails with the missing names. It also checks this job has what it needs to deploy at all.
Your values are never printed: only names.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import railway  # noqa: E402

DEPLOY_SETTINGS = ["RAILWAY_TOKEN", "RAILWAY_SERVICE_ID", "APP_URL"]   # what this GitHub environment must hold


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


def host_settings(service_id, token, fetch=None):
    """The names of the variables set on one Railway service."""
    project_id, environment_id = railway.where(token, fetch)
    data = railway.call("query ($projectId: String!, $environmentId: String!, $serviceId: String) "
                        "{ variables(projectId: $projectId, environmentId: $environmentId, serviceId: $serviceId) }",
                        {"projectId": project_id, "environmentId": environment_id, "serviceId": service_id},
                        token, fetch)
    return {name for name, value in data["variables"].items() if value}


def main():
    have_here = {k for k, v in os.environ.items() if v}
    gaps = missing_settings(DEPLOY_SETTINGS, have_here)
    if gaps:
        sys.exit("Preflight: this GitHub environment is missing " + ", ".join(gaps) + ". Add them in Settings, Environments (the setup guide shows where).")
    names = needed_settings()
    gaps = missing_settings(names, host_settings(os.environ["RAILWAY_SERVICE_ID"], os.environ["RAILWAY_TOKEN"]))
    if gaps:
        sys.exit("Preflight: the host is missing " + ", ".join(gaps) + ". Set them on the host, then run the deploy again. Nothing was deployed.")
    print("Preflight: all " + str(len(names)) + " settings FRIDAY needs exist on the host.")


if __name__ == "__main__":
    main()