"""The road kit's tests (week 19). From the top of your repo:

    python -m pytest tests/test_road.py

They are red until you fill in the TODOs, and each failure names the TODO it is waiting for. None of them needs the
network, a host or Docker: the parts that talk to the outside world take a stand-in here.
"""
import importlib.util
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
COMMIT = "1a2b3c4d5e6f708192a3b4c5d6e7f8091a2b3c4d"
IMAGE = "ghcr.io/you/friday@sha256:" + "ab" * 32


def load(rel):
    spec = importlib.util.spec_from_file_location(rel.replace("/", "_").replace(".py", ""), ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


health = load("friday/health.py")
preflight = load("scripts/preflight.py")
deploy = load("scripts/deploy.py")
check = load("scripts/check_health.py")


def test_health_reports_the_commit_and_the_environment():
    got = health.health({"FRIDAY_VERSION": COMMIT, "FRIDAY_ENV": "production"})
    assert got == {"ok": True, "version": COMMIT, "env": "production"}, f"TODO 1 in friday/health.py: /health should say which commit runs where, like {{'ok': True, 'version': '{COMMIT[:7]}...', 'env': 'production'}}. Got {got}."
    unset = health.health({})
    assert unset.get("version") == "unknown" and unset.get("env") == "unknown", f"TODO 1: with no settings, say \"unknown\", never crash. Got {unset}."


def test_preflight_names_every_missing_setting():
    got = preflight.missing_settings(["FRIDAY_API_KEY", "CARPOOL_SHEET", "FRIDAY_ENV", "CARPOOL_SHEET"], {"FRIDAY_ENV"})
    assert got == ["CARPOOL_SHEET", "FRIDAY_API_KEY"], f"TODO 2 in scripts/preflight.py: the needed names the host lacks, sorted, each once. Got {got}."
    assert preflight.missing_settings(["A"], {"A": "set"}.keys()) == [], "TODO 2: a name that exists is not missing (have can be a dictionary's keys)."


def test_preflight_reads_the_names_and_the_host(tmp_path):
    f = tmp_path / "settings.required"
    f.write_text("# a comment\nFRIDAY_ENV\n\nFRIDAY_API_KEY   # the model key\n")
    assert preflight.needed_settings(str(f)) == ["FRIDAY_ENV", "FRIDAY_API_KEY"]
    seen = []
    def fetch(req):
        seen.append(req)
        if b"projectToken" in req.data:
            return {"data": {"projectToken": {"projectId": "p1", "environmentId": "e1"}}}
        return {"data": {"variables": {"FRIDAY_ENV": "staging", "FRIDAY_API_KEY": "x", "EMPTY": ""}}}

    got = preflight.host_settings("svc-123", "token", fetch=fetch)
    assert got == {"FRIDAY_ENV", "FRIDAY_API_KEY"}
    assert seen[0].full_url == "https://backboard.railway.com/graphql/v2"
    assert seen[0].get_header("Project-access-token") == "token"
    names = preflight.needed_settings(str(ROOT / "settings.required"))
    assert "FRIDAY_ENV" in names, "settings.required lists every setting FRIDAY reads, and /health reads FRIDAY_ENV."


def test_deploy_asks_for_that_exact_image():
    update, start = deploy.deploy_requests("svc-123", "env-1", IMAGE)
    assert "serviceInstanceUpdate" in update[0] and update[1]["input"] == {"source": {"image": IMAGE}}
    assert "serviceInstanceDeployV2" in start[0] and start[1] == {"serviceId": "svc-123", "environmentId": "env-1"}
    for moving in ("ghcr.io/you/friday:latest", "ghcr.io/you/friday", "ghcr.io/you/friday@sha256:abc"):
        with pytest.raises(ValueError):
            deploy.deploy_requests("svc-123", "env-1", moving)


def test_the_health_check_wants_this_commit_here():
    good = {"ok": True, "version": COMMIT[:7], "env": "staging"}
    assert check.is_live(good, COMMIT, "staging") is True, f"TODO 4 in scripts/check_health.py: {good} is live at commit {COMMIT[:7]} on staging."
    assert check.is_live(dict(good, version=COMMIT), COMMIT, "staging") is True, "TODO 4: the full commit counts too."
    for bad, why in ((dict(good, version="9f9f9f9"), "an older box is still answering"), (dict(good, env="production"), "the wrong copy answered"),
                     (dict(good, ok=False), "it says it is not ok"), ({"error": "asleep"}, "no answer yet"), (dict(good, version="1a2"), "3 characters match far too much")):
        assert check.is_live(bad, COMMIT, "staging") is False, f"TODO 4: {bad} is not live ({why})."


def test_the_health_check_waits_for_the_new_box():
    answers = iter([RuntimeError("asleep"), {"ok": True, "version": "9f9f9f9", "env": "staging"}, {"ok": True, "version": COMMIT[:7], "env": "staging"}])

    def fetch(url):
        assert url == "https://friday-staging.example.com/health"
        a = next(answers)
        if isinstance(a, Exception):
            raise a
        return a

    got = check.wait_until_live("https://friday-staging.example.com/", COMMIT, "staging", fetch=fetch, tries=5, pause=0)
    assert got and got.get("version") == COMMIT[:7], f"TODO 4: wait through a sleeping host and an old box, then pass on the new one. Got {got}."


def jobs(text):
    """{job id: its lines} under the top-level jobs: of a workflow file."""
    out, cur, inside = {}, None, False
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith(" "):
            inside = line.startswith("jobs:")
            continue
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
        if inside and m:
            cur = m.group(1)
            out[cur] = ""
        elif inside and cur:
            out[cur] += line.strip() + "\n"
    return out


def test_the_road_runs_in_order():
    text = (ROOT / ".github/workflows/deploy.yml").read_text()
    j = jobs(text)
    assert list(j)[:3] == ["test", "staging", "production"], f"deploy.yml needs the jobs test, staging and production (Converge reads those names). Got {list(j)}."
    assert "needs: test" in j["staging"] and "needs: staging" in j["production"], "staging needs test, and production needs staging: that is the order."
    assert "environment: staging" in j["staging"] and "environment: production" in j["production"], "each deploy job uses its own GitHub environment."
    assert "packages: write" in j["staging"] and "build_and_push.sh" in j["staging"] and "build_and_push" not in j["production"], "build and push once, in staging only."
    assert "needs.staging.outputs.image" in j["production"], "production deploys the image staging tested, by its digest."
    for job in ("staging", "production"):
        assert j[job].index("preflight.py") < j[job].index("deploy.py") < j[job].index("check_health.py"), f"{job}: preflight, then deploy, then the health check."
    back = (ROOT / ".github/workflows/rollback.yml").read_text()
    assert "workflow_dispatch:" in back and re.search(r"^run-name:.*rollback", back, re.M), "rollback.yml is started by hand, and its runs are titled rollback."


def test_the_image_knows_its_commit():
    dockerfile = ROOT / "Dockerfile"
    assert dockerfile.exists(), "TODO 5: copy your week 18 Dockerfile to the top of this repo."
    text = dockerfile.read_text()
    assert re.search(r"^ARG\s+GIT_SHA\b", text, re.M) and re.search(r"^ENV\s+FRIDAY_VERSION[= ]\$\{?GIT_SHA\}?", text, re.M), \
        "TODO 5 in your Dockerfile: after FROM, add the two lines\n    ARG GIT_SHA=unknown\n    ENV FRIDAY_VERSION=$GIT_SHA\nso the image carries the commit it was built from (README, step 2)."
