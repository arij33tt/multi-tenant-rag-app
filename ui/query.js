function appendMessage(role, text) {
  const container = document.getElementById("chat-messages");
  const message = document.createElement("div");
  message.className = `chat-message ${role}-message`;
  message.innerHTML = `
    <div class="message-role">${role === "user" ? "You" : "Assistant"}</div>
    <div class="message-text">${text}</div>
  `;
  container.appendChild(message);
  container.scrollTop = container.scrollHeight;
}

async function queryDocuments(event) {
  event.preventDefault();
  const input = document.getElementById("query-text");
  const question = input.value.trim();
  if (!question) return;

  appendMessage("user", question);
  input.value = "";
  input.focus();

  const button = document.getElementById("query-button");
  button.disabled = true;
  button.textContent = "Thinking...";

  try {
    const payload = {
      question,
      top_k: 3,
    };
    const result = await request("/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    appendMessage("assistant", result.answer || JSON.stringify(result, null, 2));
  } catch (error) {
    appendMessage("assistant", `Error: ${error.message}`);
  } finally {
    button.disabled = false;
    button.textContent = "Send";
  }
}

window.addEventListener("DOMContentLoaded", () => {
  if (!getToken()) {
    window.location.href = "auth.html";
    return;
  }

  document.getElementById("chat-form").addEventListener("submit", queryDocuments);
});
