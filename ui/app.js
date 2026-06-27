const API_BASE = "http://127.0.0.1:8000";

function log(message) {
  const output = document.getElementById("log-output");
  if (!output) return;
  const line = document.createElement("div");
  line.textContent = message;
  line.className = "debug";
  output.prepend(line);
}

function getToken() {
  return localStorage.getItem("rag_token") || "";
}

function setToken(token) {
  localStorage.setItem("rag_token", token);
  const tokenField = document.getElementById("token-value");
  if (tokenField) {
    tokenField.value = token;
  }
}

async function request(path, options = {}) {
  const headers = options.headers || {};
  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const response = await fetch(`${API_BASE}${path}`, {
    headers,
    ...options,
  });
  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const body = isJson ? await response.json() : await response.text();
  log(`${options.method || "GET"} ${path} -> ${response.status}`);
  if (!response.ok) {
    throw new Error(isJson ? JSON.stringify(body, null, 2) : body);
  }
  return body;
}

async function register() {
  const payload = {
    username: document.getElementById("register-username").value,
    password: document.getElementById("register-password").value,
    tenant_id: document.getElementById("register-tenant").value,
    role: document.getElementById("register-role").value,
  };
  const result = await request("/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  setToken(result.access_token);
  document.getElementById("upload-result").textContent = "Registered and token saved.";
}

async function login() {
  const payload = {
    username: document.getElementById("login-username").value,
    password: document.getElementById("login-password").value,
  };
  const result = await request("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  setToken(result.access_token);
  document.getElementById("upload-result").textContent = "Logged in and token saved.";
}

async function uploadDocument() {
  const fileInput = document.getElementById("upload-file");
  const roles = document.getElementById("upload-roles").value;
  if (!fileInput.files.length) {
    document.getElementById("upload-result").textContent = "Please select a file.";
    return;
  }
  const form = new FormData();
  form.append("file", fileInput.files[0]);
  form.append("allowed_roles", roles);

  const result = await request("/documents/upload", {
    method: "POST",
    body: form,
  });
  document.getElementById("upload-result").textContent = JSON.stringify(result, null, 2);
  await listDocuments();
}

function renderDocuments(docs) {
  const container = document.getElementById("documents-list");
  container.innerHTML = "";
  if (!docs.length) {
    container.textContent = "No documents found.";
    return;
  }
  docs.forEach((doc) => {
    const card = document.createElement("div");
    card.className = "document-card";
    card.innerHTML = `
      <strong>${doc.filename}</strong> (${doc.allowed_roles})\n
      Tenant: ${doc.tenant_id}<br>
      Uploaded by: ${doc.uploaded_by}<br>
      Chunks: ${doc.num_chunks}<br>
      Size: ${doc.file_size_kb} KB<br>
      Created: ${doc.created_at}
    `;
    container.appendChild(card);
  });
}

async function listDocuments() {
  const docs = await request("/documents");
  renderDocuments(docs);
}

async function queryDocuments() {
  const payload = {
    question: document.getElementById("query-text").value,
    top_k: Number(document.getElementById("query-topk").value),
  };
  const result = await request("/query", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  document.getElementById("query-result").textContent = JSON.stringify(result, null, 2);
}

async function fetchAdminInfo() {
  const result = await request("/admin/info");
  document.getElementById("admin-info-result").textContent = JSON.stringify(result, null, 2);
}

function copyToken() {
  const token = getToken();
  if (!token) return;
  navigator.clipboard.writeText(token);
}

function init() {
  document.getElementById("register-button").addEventListener("click", register);
  document.getElementById("login-button").addEventListener("click", login);
  document.getElementById("upload-button").addEventListener("click", uploadDocument);
  document.getElementById("list-documents-button").addEventListener("click", listDocuments);
  document.getElementById("query-button").addEventListener("click", queryDocuments);
  document.getElementById("admin-info-button").addEventListener("click", fetchAdminInfo);
  document.getElementById("copy-token").addEventListener("click", copyToken);
}

init();
