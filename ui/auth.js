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
  window.location.href = "query.html";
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
  window.location.href = "query.html";
}

function updateAuthStatus(message) {
  const status = document.getElementById("auth-status");
  if (status) {
    status.textContent = message;
  }
}

function initAuthStatus() {
  const token = getToken();
  if (token) {
    updateAuthStatus("Logged in with saved token. You can now use Upload, Documents, Query, and Admin pages.");
  } else {
    updateAuthStatus("Not logged in. Register or login to start.");
  }
}

function logout() {
  localStorage.removeItem("rag_token");
  updateAuthStatus("Logged out. Register or login again.");
}

window.addEventListener("DOMContentLoaded", () => {
  initAuthStatus();
  document.getElementById("register-button").addEventListener("click", register);
  document.getElementById("login-button").addEventListener("click", login);
  document.getElementById("logout-button").addEventListener("click", logout);
});
