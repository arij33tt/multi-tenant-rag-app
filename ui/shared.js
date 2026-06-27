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
}

function request(path, options = {}) {
  const headers = options.headers || {};
  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return fetch(`${API_BASE}${path}`, {
    headers,
    ...options,
  }).then(async (response) => {
    const contentType = response.headers.get("content-type") || "";
    const body = contentType.includes("application/json")
      ? await response.json()
      : await response.text();
    log(`${options.method || "GET"} ${path} -> ${response.status}`);
    if (!response.ok) {
      throw new Error(typeof body === "string" ? body : JSON.stringify(body, null, 2));
    }
    return body;
  });
}

