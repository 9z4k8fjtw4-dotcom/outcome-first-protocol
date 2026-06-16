const state = {
  sessionId: null,
  threshold: 0.75,
  pendingTarget: null,
  pendingPreview: null,
  eventCount: 0,
};

const els = {
  messageInput: document.querySelector("#messageInput"),
  startButton: document.querySelector("#startButton"),
  conversation: document.querySelector("#conversation"),
  responsePanel: document.querySelector("#responsePanel"),
  qualifierInput: document.querySelector("#qualifierInput"),
  gateState: document.querySelector("#gateState"),
  previewPanel: document.querySelector("#previewPanel"),
  previewContent: document.querySelector("#previewContent"),
  briefPanel: document.querySelector("#briefPanel"),
  briefContent: document.querySelector("#briefContent"),
  eventList: document.querySelector("#eventList"),
  eventCount: document.querySelector("#eventCount"),
};

document.querySelectorAll(".threshold").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".threshold").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    state.threshold = Number(button.dataset.threshold);
  });
});

els.startButton.addEventListener("click", async () => {
  const message = els.messageInput.value.trim();
  if (!message) return;
  resetUi();
  addMessage("user", message);
  setBusy(true);
  try {
    const payload = await postJson("/api/session", { message, threshold: state.threshold });
    state.sessionId = payload.session_id;
    handlePayload(payload);
  } catch (error) {
    addMessage("system", error.message);
  } finally {
    setBusy(false);
  }
});

document.querySelectorAll(".response-button").forEach((button) => {
  button.addEventListener("click", async () => {
    if (!state.pendingTarget) return;
    const response = button.dataset.response;
    const qualifier = response === "YES_BUT" ? els.qualifierInput.value.trim() : "";
    if (response === "YES_BUT" && !qualifier) {
      els.qualifierInput.focus();
      return;
    }
    addMessage("user", response === "YES_BUT" ? `Yes, but ${qualifier}` : responseText(response));
    els.responsePanel.hidden = true;
    setBusy(true);
    try {
      const payload = await postJson("/api/confirm", {
        session_id: state.sessionId,
        target_type: state.pendingTarget.target_type,
        target_id: state.pendingTarget.target_id,
        response,
        qualifier,
      });
      state.pendingTarget = null;
      els.qualifierInput.value = "";
      handlePayload(payload);
    } catch (error) {
      addMessage("system", error.message);
      els.responsePanel.hidden = false;
    } finally {
      setBusy(false);
    }
  });
});

async function postJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.error || "Request failed");
  }
  return payload;
}

function handlePayload(payload) {
  payload.events.forEach((event) => {
    appendEvent(event);
    if (event.type === "hypothesis_ready" || event.type === "composite_summary_ready") {
      state.pendingTarget = {
        target_type: event.target_type,
        target_id: event.target_id,
      };
      addMessage("assistant", event.text);
      els.responsePanel.hidden = false;
    }
    if (event.type === "exploration_started") {
      addMessage("system", event.reason === "initial_input" ? "Exploration started." : "Exploration restarted.");
    }
    if (event.type === "goal_lock_confirmed") {
      addMessage("system", "Goal locked. Preview confirmation is still required before execution.");
    }
    if (event.type === "goal_preview_ready") {
      state.pendingPreview = event.preview;
      renderPreview(event.preview);
    }
    if (event.type === "execution_authorized") {
      openGate();
    }
    if (event.type === "olr_emitted") {
      addMessage("system", `OutcomeLearningRecord emitted: ${event.end_reason}.`);
    }
  });

  if (payload.execution_brief) {
    renderBrief(payload.execution_brief);
  }
}

function addMessage(kind, text) {
  const item = document.createElement("div");
  item.className = `message ${kind}`;
  item.textContent = text;
  els.conversation.appendChild(item);
  els.conversation.scrollTop = els.conversation.scrollHeight;
}

function renderPreview(preview) {
  const wrapper = document.createElement("div");
  wrapper.className = "preview-block";
  wrapper.innerHTML = `
    <div>
      <p class="field-label">Goal</p>
      <h2>${escapeHtml(preview.goal)}</h2>
    </div>
    <div>
      <p class="field-label">Success criteria</p>
      <p class="field-value">${escapeHtml(preview.success_criteria)}</p>
    </div>
    <div>
      <p class="field-label">Constraints</p>
      ${listHtml(preview.constraints)}
    </div>
    <div>
      <p class="field-label">Non-goals</p>
      ${listHtml(preview.non_goals)}
    </div>
    <div class="preview-actions">
      <button class="primary" data-preview-action="confirm">Confirm preview</button>
      <button class="danger" data-preview-action="reject">Reject</button>
    </div>
  `;
  els.previewContent.replaceChildren(wrapper);
  els.previewPanel.querySelector(".status-pill").textContent = "Ready";
  els.previewPanel.querySelector(".status-pill").className = "status-pill ready";

  wrapper.querySelectorAll("[data-preview-action]").forEach((button) => {
    button.addEventListener("click", () => sendPreviewAction(button.dataset.previewAction));
  });
}

async function sendPreviewAction(action) {
  if (!state.pendingPreview) return;
  setBusy(true);
  try {
    addMessage("user", action === "confirm" ? "Confirm preview" : "Reject preview");
    const payload = await postJson("/api/preview", {
      session_id: state.sessionId,
      preview_id: state.pendingPreview.preview_id,
      action,
    });
    if (action === "confirm") {
      state.pendingPreview = null;
    }
    handlePayload(payload);
  } catch (error) {
    addMessage("system", error.message);
  } finally {
    setBusy(false);
  }
}

function renderBrief(brief) {
  const wrapper = document.createElement("div");
  wrapper.className = "brief-block";
  wrapper.innerHTML = `
    <div>
      <p class="field-label">${escapeHtml(brief.title)}</p>
      <h2>${escapeHtml(brief.goal)}</h2>
    </div>
    <div>
      <p class="field-label">Next actions</p>
      ${listHtml(brief.next_actions)}
    </div>
    <div>
      <p class="field-label">Acceptance checks</p>
      ${listHtml(brief.acceptance_checks)}
    </div>
  `;
  els.briefContent.replaceChildren(wrapper);
  els.briefPanel.querySelector(".status-pill").textContent = "Authorized";
  els.briefPanel.querySelector(".status-pill").className = "status-pill ready";
}

function appendEvent(event) {
  state.eventCount += 1;
  els.eventCount.textContent = String(state.eventCount);
  const item = document.createElement("li");
  const note = eventNote(event);
  item.innerHTML = `<span class="event-type">${escapeHtml(event.type)}</span><span class="event-note">${escapeHtml(note)}</span>`;
  els.eventList.prepend(item);
}

function eventNote(event) {
  if (event.type === "goal_lock_confirmed") return "preview required";
  if (event.type === "execution_authorized") return "gate opened";
  if (event.type === "olr_emitted") return event.end_reason || "session ended";
  if (event.type === "exploration_started") return event.reason || "";
  if (event.type === "goal_preview_ready") return "awaiting confirmation";
  return "";
}

function openGate() {
  els.gateState.classList.add("open");
  els.gateState.querySelector("span:last-child").textContent = "Execution authorized";
  addMessage("assistant", "Execution is now authorized. The downstream product brief has been generated.");
}

function resetUi() {
  state.sessionId = null;
  state.pendingTarget = null;
  state.pendingPreview = null;
  state.eventCount = 0;
  els.conversation.replaceChildren();
  els.eventList.replaceChildren();
  els.eventCount.textContent = "0";
  els.responsePanel.hidden = true;
  els.previewContent.textContent = "No locked goal yet.";
  els.previewContent.className = "empty-state";
  els.briefContent.textContent = "The execution agent receives nothing until the preview is confirmed.";
  els.briefContent.className = "empty-state";
  els.gateState.classList.remove("open");
  els.gateState.querySelector("span:last-child").textContent = "Execution blocked";
  els.previewPanel.querySelector(".status-pill").textContent = "Waiting";
  els.previewPanel.querySelector(".status-pill").className = "status-pill";
  els.briefPanel.querySelector(".status-pill").textContent = "Locked";
  els.briefPanel.querySelector(".status-pill").className = "status-pill locked";
}

function setBusy(isBusy) {
  els.startButton.disabled = isBusy;
  document.querySelectorAll("button").forEach((button) => {
    if (button.classList.contains("threshold")) return;
    button.disabled = isBusy;
  });
}

function responseText(response) {
  return {
    YES: "Yes",
    NO: "No",
    NOT_SURE: "Not sure",
  }[response] || response;
}

function listHtml(items) {
  if (!items || items.length === 0) return "<p class=\"field-value\">None.</p>";
  return `<ul>${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}
