// Course code: FRIDAY's sign-in screen. Every fetch goes to this same address, so the browser sends the
// session cookie by itself (deck s2-w8-d5, note one-address). Typed words reach the page through textContent only.

const say = (text) => { document.querySelector("#status").textContent = text; };

async function api(path, body) {
  const options = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const res = await fetch(path, options);
  const data = res.status === 204 ? {} : await res.json().catch(() => ({}));
  return { res, data };
}

async function goIfSignedIn() {
  const { res } = await api("/api/me");
  if (res.ok) location.href = "index.html";
}

document.querySelector("#login").addEventListener("submit", async (event) => {
  event.preventDefault();
  const { res, data } = await api("/api/login", {
    name: document.querySelector("#login-name").value,
    password: document.querySelector("#login-password").value,
  });
  if (res.status === 429) say("Too many wrong tries. Try again in " + res.headers.get("Retry-After") + " seconds.");
  else if (!res.ok) say(data.error || "That didn't work.");
  else goIfSignedIn();
});

document.querySelector("#signup").addEventListener("submit", async (event) => {
  event.preventDefault();
  const { res, data } = await api("/api/signup", {
    name: document.querySelector("#signup-name").value,
    password: document.querySelector("#signup-password").value,
    invite: document.querySelector("#signup-invite").value,
  });
  say(res.ok ? "Signed up. Now sign in." : (data.error || "Sign-up didn't work: check each box."));
});

goIfSignedIn();
