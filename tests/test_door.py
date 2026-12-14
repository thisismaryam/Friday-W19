"""The door's limits (week 19): the token bucket, the daily limit, and /api/usage."""
import pytest

from conftest import says
from server import accounts, server, tools


@pytest.fixture
def clock(monkeypatch):
    """A clock the test moves by hand. It starts at midnight UTC."""
    now = [20000 * 86400.0]
    monkeypatch.setattr(server.time, "time", lambda: now[0])
    return now


def chat(client):
    return client.post("/api/chat", json={"message": "hello"})


def used(client):
    return client.get("/api/usage").json()["used_today"]


def test_the_eleventh_quick_message_waits(signed_in, fake_model, clock):
    fake_model([says("hi")] * 11)
    ana = signed_in("ana")
    assert [chat(ana).status_code for _ in range(10)] == [200] * 10
    refused = chat(ana)
    assert refused.status_code == 429 and refused.headers["retry-after"] == "30"
    clock[0] += 30
    assert used(ana) == 10, "a refused message is not counted"
    clock[0] += 30
    assert chat(ana).status_code == 200


def test_the_daily_limit_holds_until_the_next_day(signed_in, fake_model, clock):
    fake_model([says("hi")] * 21)
    ana = signed_in("ana")
    for _ in range(20):
        clock[0] += 60
        assert chat(ana).status_code == 200
    clock[0] += 3600
    refused = chat(ana)
    assert refused.status_code == 429 and refused.json() == {"error": "daily limit reached"}
    assert int(refused.headers["retry-after"]) == 86400 - 4800
    clock[0] += 86400
    assert used(ana) == 0, "yesterday's count is not today's"
    assert chat(ana).status_code == 200
    assert used(ana) == 1


def test_each_person_has_their_own_limits(signed_in, fake_model, clock, new_client):
    fake_model([says("hi")] * 5)
    ana, ben = signed_in("ana"), signed_in("ben")
    for _ in range(5):
        chat(ana)
    assert used(ana) == 5 and used(ben) == 0
    assert new_client().get("/api/usage").status_code == 401


KEY = "test-key-123"


@pytest.fixture
def verifier(monkeypatch, new_client):
    """verifier("a") is a client that knocks with the verifier key, and no cookie."""
    monkeypatch.setenv("FRIDAY_VERIFIER_KEY", KEY)

    def make(letter):
        c = new_client()
        c.headers["Authorization"] = f"Bearer {KEY}-{letter}"
        return c
    return make


def test_a_burst_of_40_from_the_verifier(verifier, fake_model, clock):
    fake_model([says("hi")] * 5)
    a = verifier("a")
    answers = [chat(a) for _ in range(40)]
    assert [r.status_code for r in answers] == [200] * 5 + [429] * 35
    assert all(r.json() == {"error": "daily limit reached"} for r in answers[5:30]), "the daily limit is 5"
    assert all(r.json() == {"error": "too many messages, slow down"} for r in answers[30:]), "then the bucket of 30 is empty"
    assert all(1 <= int(r.headers["retry-after"]) <= 30 for r in answers[5:]), "no verifier 429 asks for more than 30s"
    clock[0] += 30
    again = chat(a)
    assert again.status_code == 429 and again.headers["retry-after"] == "30", "waiting doesn't lift the daily limit"
    clock[0] += 30
    assert a.get("/api/usage").json() == {"user": KEY + "-a", "plan": "verifier", "used_today": 5,
                                          "limit_today": 5, "reset_in_s": 86340}


def test_the_two_verifiers_are_separate(verifier, fake_model, clock):
    fake_model([says("hi")])
    a, b = verifier("a"), verifier("b")
    task = a.post("/api/tasks", json={"title": "a's secret"}).json()
    chat(a)
    assert b.get("/api/tasks").json() == {"tasks": []}
    assert b.post(f"/api/tasks/{task['id']}/done").status_code == 404
    assert used(a) == 1 and used(b) == 0


def test_only_the_right_key_gets_in(verifier, new_client, monkeypatch):
    a = verifier("a")
    for wrong in (f"Bearer {KEY}", f"Bearer {KEY}-c", "Bearer -a"):
        assert new_client().get("/api/me", headers={"Authorization": wrong}).status_code == 401, wrong
    assert a.get("/api/me").status_code == 200
    login = new_client().post("/api/login", json={"name": KEY + "-a", "password": "locked"})
    assert login.status_code == 401, "no password opens a verifier account"
    monkeypatch.delenv("FRIDAY_VERIFIER_KEY")
    assert a.get("/api/me").status_code == 401, "no key set, no way in"


def test_forty_usage_reads_reach_a_429(verifier, clock):
    a = verifier("a")
    answers = [a.get("/api/usage") for _ in range(40)]
    assert [r.status_code for r in answers] == [200] * 30 + [429] * 10
    assert int(answers[-1].headers["retry-after"]) <= 30
    clock[0] += int(answers[-1].headers["retry-after"])
    assert a.get("/api/usage").status_code == 200


def test_a_chat_the_model_never_answered_is_not_counted(verifier, monkeypatch, clock):
    def down(url, body, key, timeout=20):
        raise tools.ModelUnreachable("no answer")
    monkeypatch.setattr(tools, "post_json", down)
    a = verifier("a")
    assert chat(a).status_code == 503
    assert used(a) == 0


def test_feedback_belongs_to_one_person(verifier, new_client):
    a, b = verifier("a"), verifier("b")
    made = a.post("/api/feedback", json={"text": "it forgot my date"})
    assert made.status_code == 201
    path = "/api/feedback/" + made.json()["id"]
    assert a.get(path).json()["text"] == "it forgot my date"
    assert b.get(path).status_code == 404
    assert new_client().get(path).status_code == 401
    assert new_client().post("/api/feedback", json={"text": "x"}).status_code == 401


def test_the_changelog_is_public(new_client):
    r = new_client().get("/api/changes")
    assert r.status_code == 200 and isinstance(r.json()["changes"], list)
