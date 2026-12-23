(() => {
  "use strict";

  const script = document.currentScript;
  const apiBase = (script?.dataset.apiBase || "").replace(/\/$/, "");
  if (!apiBase) console.warn("AIris: set data-api-base before connecting the widget.");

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
      Start patient intake
    </button>
    <section class="airis-panel" id="airis-panel" aria-label="AIris patient intake" hidden>
      <header class="airis-header">
        <div><strong>AIris</strong><span class="airis-subtitle">Patient intake</span></div>
        <button class="airis-close" type="button" aria-label="End intake and clear for next patient">×</button>
      </header>
      <div class="airis-notice">
        AIris collects patient-reported information for the practice. It does not diagnose or determine urgency.
      </div>
      <div class="airis-messages" role="log" aria-live="polite"></div>
      <form class="airis-form">
        <div class="airis-answer-control"></div>
        <div class="airis-actions">
          <button class="airis-skip" type="button" hidden>Prefer not to say</button>
          <button class="airis-send" type="submit">Continue</button>
        </div>
      </form>
      <div class="airis-error" role="alert"></div>
      <div class="airis-reset" hidden>
        <button type="button">Finish and clear for next patient</button>
      </div>
    </section>`;

  document.body.appendChild(root);

  const launcher = root.querySelector(".airis-launcher");
  const panel = root.querySelector(".airis-panel");
  const close = root.querySelector(".airis-close");
  const form = root.querySelector(".airis-form");
  const controls = root.querySelector(".airis-answer-control");
  const messages = root.querySelector(".airis-messages");
  const error = root.querySelector(".airis-error");
  const skipButton = root.querySelector(".airis-skip");
  const sendButton = root.querySelector(".airis-send");
  const resetPanel = root.querySelector(".airis-reset");

  let intakeId = null;
  let busy = false;
  let terminal = false;

  function addMessage(role, content) {
    const item = document.createElement("div");
    item.className = `airis-message airis-${role}`;
    item.textContent = content;
    messages.appendChild(item);
    messages.scrollTop = messages.scrollHeight;
  }

  function clearControls() {
    controls.replaceChildren();
    skipButton.hidden = true;
    skipButton.disabled = false;
    form.hidden = false;
    resetPanel.hidden = true;
  }

  function clearView() {
    intakeId = null;
    terminal = false;
    messages.replaceChildren();
    error.textContent = "";
    clearControls();
    panel.hidden = true;
    launcher.setAttribute("aria-expanded", "false");
    launcher.textContent = "Start next patient intake";
  }

  async function cancelActiveIntake({keepalive = false} = {}) {
    if (!intakeId || terminal || !apiBase) return;
    const idToCancel = intakeId;
    try {
      await fetch(`${apiBase}/api/v1/intakes/${idToCancel}/cancel`, {
        method: "POST",
        keepalive
      });
    } catch (err) {
      // The local UI is cleared regardless; a network failure can leave an
      // incomplete record for staff to identify in the dashboard.
      console.warn("AIris could not confirm cancellation of the interrupted intake.");
    }
  }

  function makeControl(question) {
    clearControls();
    if (!question) {
      form.hidden = true;
      return;
    }

    let control;
    if (question.type === "choice") {
      control = document.createElement("select");
      control.required = question.required;
      const placeholder = document.createElement("option");
      placeholder.value = "";
      placeholder.textContent = "Select an option";
      placeholder.disabled = true;
      placeholder.selected = true;
      control.appendChild(placeholder);
      (question.options || []).forEach((option) => {
        const item = document.createElement("option");
        item.value = option;
        item.textContent = option;
        control.appendChild(item);
      });
    } else if (question.type === "textarea") {
      control = document.createElement("textarea");
      control.rows = 3;
      control.maxLength = 4000;
      control.required = question.required;
      control.placeholder = "Type your answer…";
    } else {
      control = document.createElement("input");
      control.type = ["date", "email", "tel"].includes(question.type) ? question.type : "text";
      control.maxLength = 4000;
      control.required = question.required;
      control.placeholder = question.type === "date" ? "" : "Type your answer…";
    }

    control.className = "airis-answer";
    control.setAttribute("aria-label", question.prompt);
    controls.appendChild(control);
    skipButton.hidden = !question.allow_skip || question.required;
    sendButton.disabled = false;
    control.focus();
  }

  function activeControl() {
    return controls.querySelector(".airis-answer");
  }

  async function startIntake() {
    if (!apiBase) throw new Error("Chat service is not configured.");
    const response = await fetch(`${apiBase}/api/v1/intakes`, {
      method: "POST",
      headers: {"Content-Type": "application/json"}
    });
    if (!response.ok) throw new Error("Unable to start a new intake.");
    const data = await response.json();
    intakeId = data.intake_id;
    terminal = false;
    messages.replaceChildren();
    error.textContent = "";
    addMessage("assistant", data.assistant_message);
    makeControl(data.current_question);
  }

  async function closeForNextPatient() {
    if (busy) {
      error.textContent = "Please wait for the current response to finish saving.";
      return;
    }
    close.disabled = true;
    await cancelActiveIntake();
    clearView();
    close.disabled = false;
  }

  async function finishForNextPatient() {
    if (busy) {
      error.textContent = "Please wait for the current response to finish saving.";
      return;
    }
    await cancelActiveIntake();
    clearView();
  }

  async function openPanel() {
    panel.hidden = false;
    launcher.setAttribute("aria-expanded", "true");
    if (!intakeId) {
      try {
        await startIntake();
      } catch (err) {
        error.textContent = err.message;
      }
    }
    const control = activeControl();
    if (control) control.focus();
  }

  async function submitAnswer({skip = false} = {}) {
    if (busy || !intakeId || terminal) return;
    const control = activeControl();
    const message = skip ? null : (control?.value || "").trim();
    if (!skip && !message) {
      error.textContent = "Please enter a response or use the skip option.";
      return;
    }

    busy = true;
    error.textContent = "";
    sendButton.disabled = true;
    skipButton.disabled = true;
    close.disabled = true;

    try {
      const response = await fetch(`${apiBase}/api/v1/intakes/${intakeId}/messages`, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({message, skip})
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Your response could not be saved.");

      addMessage("user", skip ? "Prefer not to say" : message);
      addMessage("assistant", data.assistant_message);

      if (data.status !== "in_progress") {
        terminal = true;
        form.hidden = true;
        resetPanel.hidden = false;
        return;
      }
      makeControl(data.current_question);
    } catch (err) {
      error.textContent = err.message;
      sendButton.disabled = false;
      skipButton.disabled = false;
    } finally {
      busy = false;
      close.disabled = false;
    }
  }

  launcher.addEventListener("click", openPanel);
  close.addEventListener("click", closeForNextPatient);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    submitAnswer();
  });
  skipButton.addEventListener("click", () => submitAnswer({skip: true}));
  resetPanel.querySelector("button").addEventListener("click", finishForNextPatient);

  // A refresh/navigation must never rehydrate the previous patient's session.
  // keepalive gives the API a chance to mark it cancelled as the page unloads.
  window.addEventListener("pagehide", () => {
    void cancelActiveIntake({keepalive: true});
  });
})();