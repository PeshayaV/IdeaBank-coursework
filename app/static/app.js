const state = {
  user: null,
  initiatives: [],
  typeFilter: "ALL",
  statusFilter: "ALL",
  search: "",
  activeInitiative: null,
};

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const toast = $("#toast");
let toastTimer;

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  })[char]);
}

async function api(path, options = {}) {
  const requestOptions = {
    method: options.method || "GET",
    credentials: "same-origin",
    headers: { ...(options.headers || {}) },
  };
  if (options.body !== undefined) {
    requestOptions.headers["Content-Type"] = "application/json";
    requestOptions.body = JSON.stringify(options.body);
  }

  const response = await fetch(path, requestOptions);
  let payload = null;
  if (response.status !== 204) {
    const responseText = await response.text();
    if (responseText) {
      try { payload = JSON.parse(responseText); }
      catch { payload = { detail: responseText }; }
    }
  }

  if (!response.ok) {
    let message = payload?.detail || `Ошибка запроса (${response.status})`;
    if (Array.isArray(message)) message = message.map((item) => item.msg).join("; ");
    throw new Error(message);
  }
  return payload;
}

function showToast(message, isError = false) {
  toast.textContent = message;
  toast.classList.toggle("error", isError);
  toast.classList.add("visible");
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => toast.classList.remove("visible"), 3500);
}

function setAuthView() {
  $("#auth-view").hidden = false;
  $("#app-view").hidden = true;
}

function setAppView() {
  $("#auth-view").hidden = true;
  $("#app-view").hidden = false;
  const name = state.user?.full_name || "Пользователь";
  $("#user-name").textContent = name;
  $("#user-role").textContent = state.user?.role_name || "Сотрудник";
  $("#user-avatar").textContent = name.trim().charAt(0).toLocaleUpperCase("ru-RU") || "И";
}

function typeLabel(type) {
  return type === "PROPOSAL" ? "Предложение" : "Обсуждение";
}

function statusLabel(status) {
  return ({
    "рассматривается": "На рассмотрении",
    "сделано": "Сделано",
    "отклонено": "Отклонено",
  })[status] || status;
}

function statusClass(status) {
  return ({
    "рассматривается": "pill-status-review",
    "сделано": "pill-status-done",
    "отклонено": "pill-status-rejected",
  })[status] || "pill-status-review";
}

function formatDate(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "short", year: "numeric" }).format(date);
}

function renderStats() {
  const total = state.initiatives.length;
  const review = state.initiatives.filter((item) => item.current_status === "рассматривается").length;
  const done = state.initiatives.filter((item) => item.current_status === "сделано").length;
  $("#stat-total").textContent = total;
  $("#stat-review").textContent = review;
  $("#stat-done").textContent = done;
  $("#all-count").textContent = total;
}

function visibleInitiatives() {
  const search = state.search.trim().toLocaleLowerCase("ru-RU");
  return state.initiatives.filter((item) => {
    const matchesType = state.typeFilter === "ALL" || item.initiative_type === state.typeFilter;
    const matchesStatus = state.statusFilter === "ALL" || item.current_status === state.statusFilter;
    const haystack = `${item.title} ${item.description} ${item.expected_result || ""}`.toLocaleLowerCase("ru-RU");
    return matchesType && matchesStatus && (!search || haystack.includes(search));
  });
}

function renderInitiatives() {
  const grid = $("#initiative-grid");
  const items = visibleInitiatives();
  if (!items.length) {
    const isEmpty = state.initiatives.length === 0;
    grid.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">✳</div>
        <h3>${isEmpty ? "Пока нет инициатив" : "Ничего не найдено"}</h3>
        <p>${isEmpty ? "Добавьте первую идею — с неё начинается улучшение." : "Измените фильтры или поисковый запрос."}</p>
        ${isEmpty ? '<button class="button button-primary" data-action="create" type="button">Создать инициативу</button>' : ""}
      </div>`;
    return;
  }

  grid.innerHTML = items.map((item) => {
    const typeClass = item.initiative_type === "PROPOSAL" ? "pill-type-proposal" : "pill-type-discussion";
    const authorLabel = item.author_id === state.user.user_id ? "Вы" : `Участник #${item.author_id}`;
    const result = item.initiative_type === "PROPOSAL" && item.expected_result
      ? `<div class="card-result"><strong>Ожидаемый результат:</strong><span>${escapeHtml(item.expected_result)}</span></div>`
      : "";
    return `
      <article class="initiative-card">
        <div class="card-main">
          <div class="card-topline">
            <span class="pill ${typeClass}">${item.initiative_type === "PROPOSAL" ? "✳" : "◌"} ${typeLabel(item.initiative_type)}</span>
            <span class="pill ${statusClass(item.current_status)}">${statusLabel(item.current_status)}</span>
            <span class="card-date">${formatDate(item.created_at)}</span>
          </div>
          <button class="card-title" data-open-id="${Number(item.initiative_id)}" type="button">${escapeHtml(item.title)}</button>
          <p class="card-description">${escapeHtml(item.description)}</p>
          ${result}
          <div class="card-meta"><span class="mini-avatar">${escapeHtml(authorLabel.charAt(0))}</span><span>${escapeHtml(authorLabel)}</span><span>·</span><span>Инициатива #${Number(item.initiative_id)}</span></div>
        </div>
        <button class="card-open" data-open-id="${Number(item.initiative_id)}" type="button" aria-label="Открыть инициативу">↗</button>
      </article>`;
  }).join("");
}

async function loadInitiatives() {
  $("#initiative-grid").innerHTML = '<div class="loading">Загружаем инициативы…</div>';
  state.initiatives = await api("/initiatives");
  renderStats();
  renderInitiatives();
}

async function startApp() {
  state.user = await api("/auth/me");
  setAppView();
  await loadInitiatives();
}

function openCreateDialog() {
  $("#create-form").reset();
  updateExpectedResultField();
  $("#create-dialog").showModal();
}

function updateExpectedResultField() {
  const isProposal = $("#initiative-type").value === "PROPOSAL";
  $("#expected-result-wrap").hidden = !isProposal;
  $("#initiative-result").required = isProposal;
}

async function openInitiative(id) {
  const item = state.initiatives.find((candidate) => Number(candidate.initiative_id) === Number(id));
  if (!item) return;

  state.activeInitiative = item;
  const dialog = $("#detail-dialog");
  const content = $("#detail-content");
  content.innerHTML = '<div class="loading">Загружаем обсуждение…</div>';
  dialog.showModal();

  try {
    const messages = await api(`/initiatives/${item.initiative_id}/messages`);
    renderDetail(item, messages);
  } catch (error) {
    dialog.close();
    showToast(error.message, true);
  }
}

function renderDetail(item, messages) {
  const typeClass = item.initiative_type === "PROPOSAL" ? "pill-type-proposal" : "pill-type-discussion";
  const authorLabel = item.author_id === state.user.user_id ? "Вы" : `Участник #${item.author_id}`;
  const result = item.initiative_type === "PROPOSAL" && item.expected_result
    ? `<div class="detail-result"><strong>Ожидаемый результат</strong><br>${escapeHtml(item.expected_result)}</div>`
    : "";
  const messageMarkup = messages.length
    ? messages.map((message) => {
        const sender = Number(message.sender_id) === Number(state.user.user_id) ? "Вы" : `Участник #${message.sender_id}`;
        return `<article class="message-item"><div class="message-head"><strong>${escapeHtml(sender)}</strong><time>${formatDate(message.sent_at)}</time></div><p class="message-body">${escapeHtml(message.text)}</p></article>`;
      }).join("")
    : '<div class="message-empty">Будьте первым — начните обсуждение.</div>';
  const moderatorTools = state.user.role_name === "Модератор"
    ? `<div class="moderator-tools"><label for="status-select">Изменить статус инициативы</label><select id="status-select"><option value="рассматривается" ${item.current_status === "рассматривается" ? "selected" : ""}>На рассмотрении</option><option value="сделано" ${item.current_status === "сделано" ? "selected" : ""}>Сделано</option><option value="отклонено" ${item.current_status === "отклонено" ? "selected" : ""}>Отклонено</option></select><button id="save-status" class="button button-primary" type="button">Сохранить</button></div>`
    : "";

  $("#detail-content").innerHTML = `
    <div class="detail-header">
      <div>
        <div class="card-topline"><span class="pill ${typeClass}">${typeLabel(item.initiative_type)}</span><span class="pill ${statusClass(item.current_status)}">${statusLabel(item.current_status)}</span></div>
        <h2 class="detail-title">${escapeHtml(item.title)}</h2>
      </div>
      <button class="icon-button close-detail" type="button" aria-label="Закрыть">×</button>
    </div>
    <p class="detail-description">${escapeHtml(item.description)}</p>
    ${result}
    <div class="detail-meta"><span>Автор: ${escapeHtml(authorLabel)}</span><span>Создано: ${formatDate(item.created_at)}</span><span>ID: ${Number(item.initiative_id)}</span></div>
    ${moderatorTools}
    <div class="detail-divider"></div>
    <h3 class="detail-section-title">Обсуждение <span class="nav-count">${messages.length}</span></h3>
    <div class="message-list">${messageMarkup}</div>
    <form id="message-form" class="message-form"><textarea name="text" rows="2" maxlength="10000" placeholder="Напишите сообщение…" required></textarea><button class="button button-primary" type="submit">Отправить</button></form>`;

  $(".close-detail", $("#detail-content")).addEventListener("click", () => $("#detail-dialog").close());
  $("#message-form").addEventListener("submit", submitMessage);
  const saveStatus = $("#save-status");
  if (saveStatus) saveStatus.addEventListener("click", saveStatusChange);
}

async function submitMessage(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const text = new FormData(form).get("text").trim();
  if (!text || !state.activeInitiative) return;

  try {
    const initiativeId = state.activeInitiative.initiative_id;
    await api(`/initiatives/${initiativeId}/messages`, {
      method: "POST",
      body: { text },
    });
    $("#detail-dialog").close();
    await openInitiative(initiativeId);
    showToast("Сообщение добавлено");
  } catch (error) {
    showToast(error.message, true);
  }
}

async function saveStatusChange() {
  if (!state.activeInitiative) return;
  const status = $("#status-select").value;
  try {
    const updated = await api(`/initiatives/${state.activeInitiative.initiative_id}/status`, {
      method: "PATCH",
      body: { status },
    });
    $("#detail-dialog").close();
    await loadInitiatives();
    showToast("Статус обновлён, изменение записано в историю");
    state.activeInitiative = updated;
  } catch (error) {
    showToast(error.message, true);
  }
}

async function submitInitiative(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const values = new FormData(form);
  const type = values.get("initiative_type");
  const payload = {
    title: values.get("title").trim(),
    description: values.get("description").trim(),
    initiative_type: type,
  };
  if (type === "PROPOSAL") payload.expected_result = values.get("expected_result").trim();

  try {
    const created = await api("/initiatives", { method: "POST", body: payload });
    $("#create-dialog").close();
    await loadInitiatives();
    showToast("Инициатива опубликована");
    await openInitiative(created.initiative_id);
  } catch (error) {
    showToast(error.message, true);
  }
}

async function logout() {
  try {
    await api("/auth/logout", { method: "POST" });
  } catch (error) {
    // Даже если сервер недоступен, сбрасываем локальное состояние интерфейса.
  }
  state.user = null;
  state.initiatives = [];
  setAuthView();
  $("#login-form").reset();
  showToast("Вы вышли из аккаунта");
}

function setAuthMode(mode) {
  $("#login-panel").hidden = mode !== "login";
  $("#register-panel").hidden = mode !== "register";
}

function bindEvents() {
  $("#show-register").addEventListener("click", () => setAuthMode("register"));
  $("#show-login").addEventListener("click", () => setAuthMode("login"));

  $("#login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    try {
      await api("/auth/login", {
        method: "POST",
        body: { email: values.get("email"), password: values.get("password") },
      });
      await startApp();
      showToast("Добро пожаловать в IdeaBank");
    } catch (error) {
      showToast(error.message, true);
    }
  });

  $("#register-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    try {
      await api("/auth/register", {
        method: "POST",
        body: {
          full_name: values.get("full_name"),
          email: values.get("email"),
          password: values.get("password"),
        },
      });
      await startApp();
      showToast("Аккаунт создан. Добро пожаловать!");
    } catch (error) {
      showToast(error.message, true);
    }
  });

  $("#logout-button").addEventListener("click", logout);
  $("#top-create").addEventListener("click", openCreateDialog);
  $("#side-create").addEventListener("click", openCreateDialog);
  $("#initiative-grid").addEventListener("click", (event) => {
    const openButton = event.target.closest("[data-open-id]");
    if (openButton) openInitiative(Number(openButton.dataset.openId));
    if (event.target.closest('[data-action="create"]')) openCreateDialog();
  });
  $("#create-form").addEventListener("submit", submitInitiative);
  $("#initiative-type").addEventListener("change", updateExpectedResultField);
  $$(".close-dialog").forEach((button) => button.addEventListener("click", () => $("#create-dialog").close()));
  $("#search-input").addEventListener("input", (event) => {
    state.search = event.target.value;
    renderInitiatives();
  });
  $("#status-filter").addEventListener("change", (event) => {
    state.statusFilter = event.target.value;
    renderInitiatives();
  });
  $$("[data-type-filter]").forEach((button) => {
    button.addEventListener("click", () => {
      state.typeFilter = button.dataset.typeFilter;
      $$("[data-type-filter]").forEach((item) => item.classList.toggle("active", item === button));
      renderInitiatives();
    });
  });
}

async function boot() {
  bindEvents();
  setAuthMode("login");
  try {
    await startApp();
  } catch (error) {
    state.user = null;
    setAuthView();
  }
}

document.addEventListener("DOMContentLoaded", boot);
