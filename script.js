const API_BASE = "http://127.0.0.1:8000";
const composer = document.querySelector("#composer");
const input = document.querySelector("#messageInput");
const conversation = document.querySelector("#conversation");
const webToggle = document.querySelector("#webToggle");
const sourceStrip = document.querySelector("#sourceStrip");
const fileInput = document.querySelector("#fileInput");
const documentIds = new Set();

input.addEventListener("input", () => {
  input.style.height = "38px";
  input.style.height = `${Math.min(input.scrollHeight, 90)}px`;
});

function addMessage(text, role, sources = [], isError = false, warnings = []) {
  const welcome = conversation.querySelector(".welcome");
  if (welcome) welcome.remove();
  document.querySelector("#suggestions")?.remove();

  const message = document.createElement("div");
  message.className = `message ${role}${isError ? " error" : ""}`;

  const avatar = document.createElement("div");
  avatar.className = "message-avatar";
  avatar.textContent = role === "user" ? "TD" : "";

  const body = document.createElement("div");
  body.className = "message-body";
  body.textContent = text;
  message.append(avatar, body);

  if (sources.length) {
    const sourceList = document.createElement("div");
    sourceList.className = "answer-sources";
    sourceList.textContent = "Sources: ";
    sources.forEach((source, index) => {
      if (index) sourceList.append(document.createTextNode(" · "));
      const citation = document.createElement("span");
      citation.textContent = source.url
        ? source.title || source.url
        : `${source.filename}, p. ${source.page}`;
      if (source.url) {
        const link = document.createElement("a");
        link.href = source.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = citation.textContent;
        sourceList.append(link);
      } else {
        sourceList.append(citation);
      }
    });
    body.append(sourceList);
  }

  warnings.forEach((warning) => {
    const notice = document.createElement("div");
    notice.className = "message-warning";
    notice.textContent = warning;
    body.append(notice);
  });

  conversation.append(message);
  conversation.scrollTop = conversation.scrollHeight;
}

async function responseJson(response) {
  const result = await response.json();
  if (!response.ok) {
    throw new Error(result.detail || `Request failed (${response.status}).`);
  }
  return result;
}

composer.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;

  addMessage(text, "user");
  input.value = "";
  input.style.height = "38px";
  const sendButton = document.querySelector("#sendButton");
  sendButton.disabled = true;

  const loading = document.createElement("div");
  loading.className = "message assistant loading";
  loading.innerHTML = '<div class="message-avatar"></div><div class="message-body">Searching your sources…</div>';
  conversation.append(loading);
  conversation.scrollTop = conversation.scrollHeight;

  try {
    const response = await fetch(`${API_BASE}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: text,
        document_ids: [...documentIds],
        search_web: webToggle.classList.contains("active"),
      }),
    });
    const result = await responseJson(response);
    loading.remove();
    addMessage(
      result.answer,
      "assistant",
      [
        ...result.sources,
        ...result.web_results.map((item) => ({ title: item.title, url: item.url })),
      ],
      false,
      result.warnings || []
    );
  } catch (error) {
    loading.remove();
    addMessage(`Couldn't get a response: ${error.message}`, "assistant", [], true);
  } finally {
    sendButton.disabled = false;
    input.focus();
  }
});

document.querySelectorAll(".suggestion").forEach((button) => {
  button.addEventListener("click", () => {
    input.value = button.dataset.prompt;
    input.focus();
  });
});

document.querySelector("#newChat").addEventListener("click", () => {
  conversation.innerHTML = `
    <div class="welcome">
      <div class="welcome-mark" aria-hidden="true"><span></span><span></span><span></span></div>
      <h1>How can I help you today?</h1>
    </div>
    <div class="suggestions" id="suggestions">
      <button class="suggestion" data-prompt="Summarize my uploaded document"><span class="suggestion-icon">▤</span><span><strong>Summarize a document</strong><small>Get the key points from your PDF</small></span></button>
      <button class="suggestion" data-prompt="Explain Retrieval-Augmented Generation"><span class="suggestion-icon">◎</span><span><strong>Explain a concept</strong><small>Break down RAG architecture</small></span></button>
      <button class="suggestion" data-prompt="Search the latest AI research"><span class="suggestion-icon">⌕</span><span><strong>Search the web</strong><small>Find recent and reliable sources</small></span></button>
    </div>`;
  document.querySelectorAll(".suggestion").forEach((button) => {
    button.addEventListener("click", () => {
      input.value = button.dataset.prompt;
      input.focus();
    });
  });
});

document.querySelector("#attachButton").addEventListener("click", () => fileInput.click());

fileInput.addEventListener("change", async () => {
  const file = fileInput.files[0];
  if (!file) return;
  const formData = new FormData();
  formData.append("file", file);

  try {
    const response = await fetch(`${API_BASE}/api/documents/upload`, {
      method: "POST",
      body: formData,
    });
    const uploaded = await responseJson(response);
    documentIds.add(uploaded.id);

    const chip = document.createElement("div");
    chip.className = "source-chip";
    const badge = document.createElement("span");
    badge.className = "pdf-icon";
    badge.textContent = "PDF";
    const detail = document.createElement("span");
    const name = document.createElement("strong");
    name.textContent = uploaded.filename;
    const size = document.createElement("small");
    size.textContent = `${(file.size / 1024 / 1024).toFixed(1)} MB · ${uploaded.pages} pages`;
    detail.append(name, size);
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "remove-source";
    remove.textContent = "×";
    remove.setAttribute("aria-label", `Remove ${uploaded.filename}`);
    remove.addEventListener("click", async () => {
      try {
        const deleteResponse = await fetch(`${API_BASE}/api/documents/${uploaded.id}`, { method: "DELETE" });
        if (!deleteResponse.ok) throw new Error(`Could not remove document (${deleteResponse.status}).`);
        documentIds.delete(uploaded.id);
        chip.remove();
        if (!sourceStrip.children.length) sourceStrip.style.display = "none";
      } catch (error) {
        addMessage(`Couldn't remove the PDF: ${error.message}`, "assistant", [], true);
      }
    });
    chip.append(badge, detail, remove);
    sourceStrip.append(chip);
    sourceStrip.style.display = "flex";
  } catch (error) {
    addMessage(`Couldn't upload the PDF: ${error.message}`, "assistant", [], true);
  } finally {
    fileInput.value = "";
  }
});

webToggle.addEventListener("click", () => webToggle.classList.toggle("active"));
