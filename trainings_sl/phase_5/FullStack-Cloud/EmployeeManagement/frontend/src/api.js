const BASE = import.meta.env.VITE_API_URL || "/api";

async function request(path, options = {}) {
  const res = await fetch(BASE + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(
      typeof body.detail === "string" ? body.detail : "Request failed"
    );
  }
  return res.status === 204 ? null : res.json();
}

export const getEmployees = () => request("/employees");
export const createEmployee = (e) =>
  request("/employees", { method: "POST", body: JSON.stringify(e) });
export const updateEmployee = (id, e) =>
  request(`/employees/${id}`, { method: "PUT", body: JSON.stringify(e) });
export const deleteEmployee = (id) =>
  request(`/employees/${id}`, { method: "DELETE" });
export const deleteAllEmployees = () =>
  request("/employees", { method: "DELETE" });
