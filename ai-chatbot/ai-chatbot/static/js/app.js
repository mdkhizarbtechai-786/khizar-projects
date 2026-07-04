(() => {
  const log = document.getElementById("log");
  const logEmpty = document.getElementById("logEmpty");
  const composer = document.getElementById("composer");
  const input = document.getElementById("messageInput");
  const sendBtn = document.getElementById("sendBtn");
  const resetBtn = document.getElementById("resetBtn");
  const modelNameEl = document.getElementById("modelName");
  const sessionIdEl = document.getElementById("sessionId");
  const turnCountEl = document.getElementById("turnCount");
  const template = document.getElementById("messageTemplate");

  const PROVIDER = "gemini";
  let isSending = false;

  // ---------- helpers ----------

  function formatTime(iso) {
    try {
      const d = new Date(iso);
      return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    } catch {
      return "";
    }
  }

  function renderMessage({ role, content, ts, provider }) {
    logEmpty.style.display = "none";
    const node = template.content.cloneNode(true);
    const article = node.querySelector(".msg");
    article.classList.add(role);
    if (role === "assistant" && provider) {
      article.classList.add(`provider-${provider}`);
    }
    node.querySelector(".msg-role").textContent = role === "user" ? "You" : (provider || "assistant");
    node.querySelector(".msg-time").textContent = formatTime(ts || new Date().toISOString());
    node.querySelector(".msg-body").textContent = content;
    log.appendChild(node);
    log.scrollTop = log.scrollHeight;
    return article;
  }

  function renderTyping(provider) {
    const node = template.content.cloneNode(true);
    const article = node.querySelector(".msg");
    article.classList.add("assistant", `provider-${provider}`, "is-pending");
    node.querySelector(".msg-role").textContent = provider;
    node.querySelector(".msg-time").textContent = "now";
    const body = node.querySelector(".msg-body");
    body.classList.add("is-typing");
    body.innerHTML = "<span></span><span></span><span></span>";
    log.appendChild(node);
    log.scrollTop = log.scrollHeight;
    return log.lastElementChild;
  }

  function renderError(message) {
    const div = document.createElement("div");
    div.className = "error-banner";
    div.textContent = message;
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
  }

  function autosize() {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 160) + "px";
  }

  function setSending(state) {
    isSending = state;
    sendBtn.disabled = state;
    input.disabled = state;
  }

  // ---------- load existing session history ----------

  async function loadHistory() {
    try {
      const res = await fetch("/api/history");
      const data = await res.json();
      sessionIdEl.textContent = `#${(data.conversation_id || "").slice(0, 8)}`;
      const history = data.history || [];
      history.forEach((m) => renderMessage(m));
      turnCountEl.textContent = `${Math.floor(history.length / 2)} turns`;
    } catch (err) {
      sessionIdEl.textContent = "offline";
    }
  }

  // ---------- send message ----------

  async function sendMessage(text) {
    renderMessage({ role: "user", content: text, ts: new Date().toISOString() });
    const typingEl = renderTyping(PROVIDER);
    setSending(true);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      const data = await res.json();
      typingEl.remove();

      if (!res.ok) {
        renderError(data.error || "Something went wrong reaching the model.");
        return;
      }

      renderMessage(data.reply);
      turnCountEl.textContent = `${data.turn_count} turns`;
      if (data.reply.model) modelNameEl.textContent = data.reply.model;
    } catch (err) {
      typingEl.remove();
      renderError("Network error — check your connection and try again.");
    } finally {
      setSending(false);
      input.focus();
    }
  }

  composer.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text || isSending) return;
    input.value = "";
    autosize();
    sendMessage(text);
  });

  input.addEventListener("input", autosize);

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      composer.requestSubmit();
    }
  });

  resetBtn.addEventListener("click", async () => {
    await fetch("/api/reset", { method: "POST" });
    log.innerHTML = "";
    log.appendChild(logEmpty);
    logEmpty.style.display = "block";
    turnCountEl.textContent = "0 turns";
    loadHistory();
  });

  loadHistory();
})();
