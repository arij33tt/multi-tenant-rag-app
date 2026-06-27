async function fetchAdminInfo() {
  const result = await request("/admin/info");
  document.getElementById("admin-info-result").textContent = JSON.stringify(result, null, 2);
}

document.getElementById("admin-info-button").addEventListener("click", fetchAdminInfo);
