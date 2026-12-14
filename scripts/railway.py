"""The few calls FRIDAY's road makes to Railway's API.

RAILWAY_TOKEN is a PROJECT token (Project settings, Tokens). It only works inside one project environment.
"""
import json
import urllib.error
import urllib.request

API = "https://backboard.railway.com/graphql/v2"


def call(query, variables, token, fetch=None):
    """Sends one GraphQL request and returns its "data". Stops with Railway's own words when it says no."""
    req = urllib.request.Request(API, data=json.dumps({"query": query, "variables": variables}).encode(),
                                 method="POST", headers={"Project-Access-Token": token,
                                                         "Content-Type": "application/json",
                                                         "User-Agent": "friday-deploy/1.0"})
    if fetch is None:
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                answer = json.load(r)
        except urllib.error.HTTPError as e:
            raise SystemExit(f"Railway answered {e.code}: {e.read().decode(errors='replace')[:300]}")
    else:
        answer = fetch(req)
    if answer.get("errors"):
        raise SystemExit("Railway said no: " + "; ".join(str(e.get("message")) for e in answer["errors"]))
    return answer["data"]


def where(token, fetch=None):
    """(projectId, environmentId) this token belongs to."""
    found = call("query { projectToken { projectId environmentId } }", {}, token, fetch)["projectToken"]
    return found["projectId"], found["environmentId"]
