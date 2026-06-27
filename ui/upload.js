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
}

document.getElementById("upload-button").addEventListener("click", uploadDocument);
