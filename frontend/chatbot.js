(() => {
  "use strict";

  const script = document.currentScript;
  const apiBase = (script?.dataset.apiBase || "").replace(/\/$/, "");
  if (!apiBase) console.warn("AIris: set data-api-base before connecting the widget.");

  // Load the stylesheet next to this script so Squarespace needs one script tag.
  if (script?.src) {
    const cssUrl = new URL("chatbot.css", script.src).href;
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = cssUrl;
    document.head.appendChild(link);
  }

  const root = document.createElement("div");
  root.id = "airis-chat-root";
  root.innerHTML = `
    <button class="airis-launcher" type="button" aria-expanded="false" aria-controls="airis-panel">
      Chat with AIris
    </button>
    <section class="airis-panel" id="airis-panel" aria-label="AIris patient intake" hidden>
      <header class="airis-header">
        <strong>AIris</strong>
        <button class="airis-close" type="button" aria-label="Close chat">×</button>
      </header>
      <div class="airis-notice">
        AIris collects information for the practice. It does not provide a diagnosis.
        This development version is not available for clinical screening.
      </div>
      <div class="airis-messages" role="log" aria-live="polite"></div>
      <form class="airis-form">
        <label class="airis-sr-only" for="airis-input">Your message</label>
        <input id="airis-input" name="message" maxlength="4000" autocomplete="off"
          placeholder="Type your message…" required />
        <button type="submit">Send</button>
      </form>
      <div class="airis-error" role="alert"></div>
    </section>`;

  document.body.appendChild(root);

  const launcher = root.querySelector(".airis-launcher");
  const panel = root.querySelector(".airis-panel");
  const close = root.querySelector(".airis-close");
  const form = root.querySelector(".airis-form");
  const input = root.querySelector("#airis-input");
  const messages = root.querySelector(".airis-messages");
  const error = root.querySelector(".airis-error");

  let sessionId = null;
  let busy = false;

  function addMessage(role, content) {
    const item = document.createElement("div");
    item.className = `airis-message airis-${role}`;
    item.textContent = content;
    messages.appendChild(item);
    messages.scrollTop = messages.scrollHeight;
  }

  async function ensureSession() {
    if (sessionId) return;
    if (!apiBase) throw new Error("Chat service is not configured.");
    const response = await fetch(`${apiBase}/api/v1/sessions`, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: "{}"
    });
    if (!response.ok) throw new Error("Unable to start a session.");
    const data = await response.json();
    sessionId = data.session_id;
    addMessage("assistant", "Hello, I'm AIris. This development assistant is not yet configured for clinical screening.");
  }

  launcher.addEventListener("click", async () => {
    panel.hidden = false;
    launcher.setAttribute("aria-expanded", "true");
    try {
      await ensureSession();
    } catch (err) {
      error.textContent = err.message;
    }
    input.focus();
  });

  close.addEventListener("click", () => {
    panel.hidden = true;
    launcher.setAttribute("aria-expanded", "false");
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (busy || !input.value.trim() || !sessionId) return;

    const message = input.value.trim();
    input.value = "";
    addMessage("user", message);
    busy = true;
    error.textContent = "";

    try {
      const response = await fetch(`${apiBase}/api/v1/sessions/${sessionId}/messages`, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({message})
      });
      if (!response.ok) throw new Error("Message could not be sent.");
      const data = await response.json();
      addMessage("assistant", data.assistant_message);
    } catch (err) {
      error.textContent = err.message;
    } finally {
      busy = false;
      input.focus();
    }
  });
})();
