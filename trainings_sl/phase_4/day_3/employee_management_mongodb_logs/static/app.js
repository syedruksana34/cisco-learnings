const state = { employees: [], editingId: null };
const $ = (selector) => document.querySelector(selector);
const form = $("#employee-form");
const dialog = $("#employee-dialog");
const rows = $("#employee-rows");
const salaryNumber = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 });

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...options.headers },
  });
  const payload = response.status === 204 ? null : await response.json();
  if (!response.ok) {
    const detail = Array.isArray(payload?.detail)
      ? payload.detail.map((item) => item.msg).join("; ")
      : payload?.detail;
    throw new Error(detail || "The request could not be completed.");
  }
  return payload;
}

function showNotice(message, isError = false) {
  const notice = $("#notice");
  notice.textContent = message;
  notice.classList.toggle("error", isError);
}

function updateConnection(isConnected) {
  $("#connection-dot").className = `connection-dot ${isConnected ? "connected" : "disconnected"}`;
  $("#connection-label").textContent = isConnected ? "MongoDB connected" : "MongoDB unavailable";
}

function initials(name) {
  return name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
}

function render() {
  const search = $("#search").value.trim().toLowerCase();
  const visibleEmployees = state.employees.filter((employee) =>
    [employee.full_name, employee.email, employee.department, employee.job_title]
      .some((value) => value.toLowerCase().includes(search)),
  );
  const departments = new Set(state.employees.map((employee) => employee.department.toLowerCase()));
  const average = state.employees.length
    ? state.employees.reduce((total, employee) => total + employee.salary, 0) / state.employees.length
    : null;

  $("#employee-count").textContent = state.employees.length;
  $("#department-count").textContent = departments.size;
  $("#average-salary").textContent = average === null ? "-" : salaryNumber.format(average);
  $("#result-count").textContent = `${visibleEmployees.length} ${visibleEmployees.length === 1 ? "employee" : "employees"}`;

  if (!visibleEmployees.length) {
    rows.innerHTML = `<tr><td class="table-message" colspan="5">${search ? "No matching employees." : "No employees yet. Add your first employee to start the directory."}</td></tr>`;
    return;
  }

  rows.innerHTML = visibleEmployees.map((employee) => `
    <tr>
      <td><div class="person"><span class="avatar">${escapeHtml(initials(employee.full_name))}</span><span><span class="person-name">${escapeHtml(employee.full_name)}</span><span class="person-email">${escapeHtml(employee.email)}</span></span></div></td>
      <td>${escapeHtml(employee.department)}</td>
      <td>${escapeHtml(employee.job_title)}</td>
      <td class="salary">${salaryNumber.format(employee.salary)}</td>
      <td><div class="row-actions"><button type="button" data-action="edit" data-id="${employee.id}">Edit</button><button class="remove" type="button" data-action="delete" data-id="${employee.id}">Delete</button></div></td>
    </tr>
  `).join("");
}

async function loadEmployees() {
  try {
    const [health, employees] = await Promise.all([api("/api/health"), api("/api/employees")]);
    state.employees = employees;
    updateConnection(health.status === "ok");
    showNotice("");
  } catch (error) {
    updateConnection(false);
    showNotice(error.message || "Could not load employee records.", true);
  }
  render();
}

function openForm(employee = null) {
  form.reset();
  state.editingId = employee?.id ?? null;
  $("#form-title").textContent = employee ? "Edit employee" : "Add employee";
  $("#save-employee").textContent = employee ? "Save changes" : "Save employee";
  $("#form-error").textContent = "";
  if (employee) {
    for (const field of ["full_name", "email", "department", "job_title", "salary"]) {
      form.elements[field].value = employee[field];
    }
  }
  dialog.showModal();
}

$("#add-employee").addEventListener("click", () => openForm());
$("#close-dialog").addEventListener("click", () => dialog.close());
$("#cancel-dialog").addEventListener("click", () => dialog.close());
$("#search").addEventListener("input", render);

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(form));
  payload.full_name = payload.full_name.trim();
  payload.email = payload.email.trim().toLowerCase();
  payload.department = payload.department.trim();
  payload.job_title = payload.job_title.trim();
  payload.salary = Number(payload.salary);
  const button = $("#save-employee");
  button.disabled = true;
  try {
    const editing = state.editingId !== null;
    const path = editing ? `/api/employees/${state.editingId}` : "/api/employees";
    await api(path, { method: editing ? "PUT" : "POST", body: JSON.stringify(payload) });
    dialog.close();
    await loadEmployees();
    showNotice(editing ? "Employee updated." : "Employee added.");
  } catch (error) {
    $("#form-error").textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

rows.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  const employee = state.employees.find((item) => item.id === button.dataset.id);
  if (!employee) return;
  if (button.dataset.action === "edit") {
    openForm(employee);
    return;
  }
  if (!window.confirm(`Delete ${employee.full_name}? This cannot be undone.`)) return;
  try {
    await api(`/api/employees/${employee.id}`, { method: "DELETE" });
    await loadEmployees();
    showNotice("Employee deleted.");
  } catch (error) {
    showNotice(error.message, true);
  }
});

loadEmployees();
