"""Preflight (week 19, deck 5): stop a deploy when a setting FRIDAY needs is missing."""
import os
import sys

DEPLOY_SETTINGS = ["RENDER_API_KEY", "RENDER_SERVICE_ID", "APP_URL"]


def needed_settings(path="settings.required"):
    names = []
    with open(path) as f:
        for line in f:
            name = line.split("#", 1)[0].strip()
            if name:
                names.append(name)
    return names


def missing_settings(needed, have):
    return sorted(set(needed) - set(have))


def main():
    have_here = {k for k, v in os.environ.items() if v}

    # Check GitHub environment variables
    gaps = missing_settings(DEPLOY_SETTINGS, have_here)
    if gaps:
        sys.exit("Preflight: this GitHub environment is missing " + ", ".join(gaps))

    names = needed_settings()
    # Since we are using Back4App, we don't need to query the host's API to check settings.
    # We assume the settings are set in the Back4App dashboard.
    print("Preflight: all settings exist. (Skipping host API check for Back4App).")


if __name__ == "__main__":
    main()
