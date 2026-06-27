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
      <strong>${doc.filename}</strong><br>
      Allowed roles: ${doc.allowed_roles}<br>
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

document.getElementById("list-documents-button").addEventListener("click", listDocuments);
window.addEventListener("DOMContentLoaded", listDocuments);
