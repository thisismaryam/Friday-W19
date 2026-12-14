// FRIDAY's main page: chat, tasks, today's count and feedback. Words reach the page through textContent only.
const $ = (selector) => document.querySelector(selector);

async function api(path, body) {
  const options = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const res = await fetch(path, options);
  if (res.status === 401) location.href = "account.html";
  const data = res.status === 204 ? {} : await res.json().catch(() => ({}));
  return { res, data };
}

function showMessage(text, sender) {
  const div = document.createElement("div");
  div.classList.add("message", sender);
  div.textContent = text;
  $("#chat-box").append(div);
  $("#chat-box").scrollTop = $("#chat-box").scrollHeight;
  return div;
}

function showUsage(usage) {
  $("#usage").textContent = usage.used_today + " of " + usage.limit_today + " messages used today";
}

function waitWords(res, data) {
  const seconds = Number(res.headers.get("Retry-After"));
  if (data.error === "daily limit reached") return "You've used all of today's messages. They come back at 5am.";
  return "Too fast. Try again in " + seconds + " seconds.";
}

async function showTasks() {
  const { res, data } = await api("/api/tasks");
  if (!res.ok) return;
  $("#tasks").replaceChildren();
  for (const task of data.tasks) {
    const item = document.createElement("li");
    const when = [task.due, task.repeats].filter(Boolean).join(", ");
    item.textContent = task.title + (when ? " (" + when + ")" : "") + (task.done ? " ✓" : " ");
    if (!task.done) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = "Done";
      button.addEventListener("click", async () => { await api("/api/tasks/" + task.id + "/done", {}); showTasks(); });
      item.append(button);
    }
    $("#tasks").append(item);
  }
}

$("#chat").addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = $("#user-input").value.trim();
  if (!text) return;
  showMessage(text, "user");
  $("#user-input").value = "";
  $("#send-btn").disabled = true;
  const reply = showMessage("...", "bot");
  try {
    const { res, data } = await api("/api/chat", { message: text });
    if (res.ok) {
      reply.textContent = data.reply;
      showUsage(data.usage);
      showTasks();
    } else if (res.status === 429) reply.textContent = waitWords(res, data);
    else reply.textContent = data.error || "Something went wrong. Try again.";
  } catch {
    reply.textContent = "I can't reach FRIDAY. Check your internet and try again.";
  } finally {
    $("#send-btn").disabled = false;
  }
});

$("#feedback").addEventListener("submit", async (event) => {
  event.preventDefault();
  const { res } = await api("/api/feedback", { text: $("#feedback-text").value });
  if (res.ok) $("#feedback-text").value = "";
  $("#status").textContent = res.ok ? "Thanks, saved." : "That didn't send. Try again.";
});

$("#logout").addEventListener("click", async () => {
  await api("/api/logout", {});
  location.href = "account.html";
});

(async () => {
  const me = await api("/api/me");
  if (!me.res.ok) return;
  $("#hello").textContent = "Hi, " + me.data.name;
  showTasks();
  const usage = await api("/api/usage");
  if (usage.res.ok) showUsage(usage.data);
})();
