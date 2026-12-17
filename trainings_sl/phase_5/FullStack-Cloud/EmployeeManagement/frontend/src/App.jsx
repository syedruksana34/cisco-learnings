import { useEffect, useMemo, useState } from "react";
import {
  createEmployee,
  deleteAllEmployees,
  deleteEmployee,
  getEmployees,
  updateEmployee,
} from "./api.js";

const emptyForm = {
  name: "",
  age: "",
  salary: "",
  department: "",
};

const numberFormat = new Intl.NumberFormat(undefined, {
  maximumFractionDigits: 2,
});

export default function App() {
  const [employees, setEmployees] = useState([]);
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadEmployees() {
    setLoading(true);
    setError("");
    try {
      setEmployees(await getEmployees());
    } catch (err) {
      setError(err.message || "Unable to load employees.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadEmployees();
  }, []);

  const filteredEmployees = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return employees;

    return employees.filter((employee) =>
      [
        employee.id,
        employee.name,
        employee.age,
        employee.salary,
        employee.department,
      ]
        .join(" ")
        .toLowerCase()
        .includes(term),
    );
  }, [employees, search]);

  const totalSalary = employees.reduce(
    (total, employee) => total + Number(employee.salary || 0),
    0,
  );
  const departments = new Set(
    employees.map((employee) => employee.department).filter(Boolean),
  ).size;

  function onChange(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  }

  function resetForm() {
    setEditingId(null);
    setForm(emptyForm);
  }

  async function onSubmit(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    setSaving(true);

    const employee = {
      name: form.name.trim(),
      age: Number(form.age),
      salary: Number(form.salary),
      department: form.department.trim(),
    };

    try {
      if (editingId !== null) {
        await updateEmployee(editingId, employee);
        setNotice("Employee details updated.");
      } else {
        await createEmployee(employee);
        setNotice("Employee added to the directory.");
      }
      resetForm();
      await loadEmployees();
    } catch (err) {
      setError(err.message || "Unable to save this employee.");
    } finally {
      setSaving(false);
    }
  }

  function onEdit(employee) {
    setError("");
    setNotice("");
    setEditingId(employee.id);
    setForm({
      name: employee.name,
      age: String(employee.age),
      salary: String(employee.salary),
      department: employee.department,
    });
    document.getElementById("employee-form")?.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });
  }

  async function onDelete(employee) {
    if (!window.confirm(`Remove ${employee.name} from the directory?`)) return;
    setError("");
    setNotice("");
    try {
      await deleteEmployee(employee.id);
      setNotice(`${employee.name} was removed.`);
      if (editingId === employee.id) resetForm();
      await loadEmployees();
    } catch (err) {
      setError(err.message || "Unable to remove this employee.");
    }
  }

  async function onDeleteAll() {
    if (
      !window.confirm(
        `Delete all ${employees.length} employees? This cannot be undone.`,
      )
    ) {
      return;
    }
    setError("");
    setNotice("");
    try {
      const result = await deleteAllEmployees();
      resetForm();
      setNotice(
        `${result.deleted_count} ${
          result.deleted_count === 1 ? "employee" : "employees"
        } removed.`,
      );
      await loadEmployees();
    } catch (err) {
      setError(err.message || "Unable to clear the employee directory.");
    }
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="PeopleDesk home">
          <span className="brand-mark" aria-hidden="true">
            P
          </span>
          <span>PeopleDesk</span>
        </a>
        <span className="topbar-label">PEOPLE OPERATIONS</span>
      </header>

      <section className="page-content">
        <div className="page-heading">
          <div>
            <p className="eyebrow">OVERVIEW</p>
            <h1>Employee directory</h1>
            <p className="page-description">
              Manage your people, roles, and employee details in one place.
            </p>
          </div>
          <a className="heading-link" href="#employee-form">
            <span aria-hidden="true">＋</span> Add employee
          </a>
        </div>

        <section className="stats-grid" aria-label="Directory summary">
          <article className="stat-card">
            <div className="stat-icon people-icon" aria-hidden="true">
              <svg viewBox="0 0 24 24">
                <path d="M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                <circle cx="10" cy="7" r="4" />
                <path d="M20 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
              </svg>
            </div>
            <div>
              <p className="stat-label">Total employees</p>
              <p className="stat-value">{employees.length}</p>
            </div>
            <span className="stat-footnote">In your directory</span>
          </article>
          <article className="stat-card">
            <div className="stat-icon salary-icon" aria-hidden="true">
              <svg viewBox="0 0 24 24">
                <rect x="3" y="5" width="18" height="14" rx="2" />
                <path d="M3 10h18M7 15h3" />
              </svg>
            </div>
            <div>
              <p className="stat-label">Combined salary</p>
              <p className="stat-value">{numberFormat.format(totalSalary)}</p>
            </div>
            <span className="stat-footnote">Across all employees</span>
          </article>
          <article className="stat-card">
            <div className="stat-icon role-icon" aria-hidden="true">
              <svg viewBox="0 0 24 24">
                <rect x="3" y="7" width="18" height="14" rx="2" />
                <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18M10 12v2h4v-2" />
              </svg>
            </div>
            <div>
              <p className="stat-label">Departments</p>
              <p className="stat-value">{departments}</p>
            </div>
            <span className="stat-footnote">Represented in your directory</span>
          </article>
        </section>

        {error && (
          <div className="feedback error-feedback" role="alert">
            <span className="feedback-symbol" aria-hidden="true">
              !
            </span>
            <span>{error}</span>
            {!employees.length && (
              <button className="text-button" onClick={loadEmployees}>
                Try again
              </button>
            )}
          </div>
        )}
        {notice && (
          <div className="feedback success-feedback" role="status">
            <span className="feedback-symbol" aria-hidden="true">
              ✓
            </span>
            {notice}
          </div>
        )}

        <section className="directory-panel" aria-labelledby="directory-title">
          <div className="panel-heading">
            <div>
              <h2 id="directory-title">All employees</h2>
              <p>Browse and manage everyone on your team.</p>
            </div>
            <div className="directory-tools">
              <label className="search-field">
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <circle cx="11" cy="11" r="7" />
                  <path d="m20 20-4-4" />
                </svg>
                <input
                  type="search"
                  placeholder="Search employees..."
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  aria-label="Search employees"
                />
              </label>
              {employees.length > 0 && (
                <button className="clear-button" onClick={onDeleteAll}>
                  Clear directory
                </button>
              )}
            </div>
          </div>

          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th scope="col">Employee</th>
                  <th scope="col">Employee ID</th>
                  <th scope="col">Age</th>
                  <th scope="col">Department</th>
                  <th scope="col">Salary</th>
                  <th scope="col" className="actions-heading">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr>
                    <td colSpan="6" className="table-message">
                      <span className="spinner" aria-hidden="true" />
                      Loading employee directory...
                    </td>
                  </tr>
                ) : filteredEmployees.length ? (
                  filteredEmployees.map((employee) => (
                    <tr key={employee.id}>
                      <td>
                        <div className="employee-cell">
                          <span className="avatar" aria-hidden="true">
                            {employee.name?.trim().charAt(0).toUpperCase() ||
                              "?"}
                          </span>
                          <span className="employee-name">{employee.name}</span>
                        </div>
                      </td>
                      <td>
                        <span className="id-badge">#{employee.id}</span>
                      </td>
                      <td>{employee.age}</td>
                      <td>
                        <span className="department-badge">
                          {employee.department}
                        </span>
                      </td>
                      <td className="salary-cell">
                        {numberFormat.format(Number(employee.salary))}
                      </td>
                      <td>
                        <div className="row-actions">
                          <button
                            className="row-action edit-action"
                            onClick={() => onEdit(employee)}
                            aria-label={`Edit ${employee.name}`}
                          >
                            Edit
                          </button>
                          <button
                            className="row-action delete-action"
                            onClick={() => onDelete(employee)}
                            aria-label={`Delete ${employee.name}`}
                          >
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="6" className="empty-cell">
                      <div className="empty-state">
                        <span className="empty-icon" aria-hidden="true">
                          <svg viewBox="0 0 24 24">
                            <circle cx="9" cy="8" r="4" />
                            <path d="M3 21v-2a6 6 0 0 1 12 0v2M19 8v6M22 11h-6" />
                          </svg>
                        </span>
                        <strong>
                          {search
                            ? "No employees match your search"
                            : "Your directory is ready"}
                        </strong>
                        <span>
                          {search
                            ? "Try another name, ID, age, or department."
                            : "Add your first employee using the form below."}
                        </span>
                      </div>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
          <div className="table-footer">
            <span>
              Showing{" "}
              <strong>{loading ? "—" : filteredEmployees.length}</strong> of{" "}
              <strong>{loading ? "—" : employees.length}</strong> employees
            </span>
          </div>
        </section>

        <section
          className="form-panel"
          id="employee-form"
          aria-labelledby="form-title"
        >
          <div className="panel-heading form-panel-heading">
            <div>
              <p className="eyebrow">DIRECTORY DETAILS</p>
              <h2 id="form-title">
                {editingId !== null ? "Edit employee" : "Add an employee"}
              </h2>
              <p>
                {editingId !== null
                  ? "Update the employee information below."
                  : "Enter the details to add someone to your directory."}
              </p>
            </div>
            {editingId !== null && (
              <button className="cancel-link" type="button" onClick={resetForm}>
                Cancel editing
              </button>
            )}
          </div>
          <form onSubmit={onSubmit}>
            <div className="form-grid">
              <label className="form-field">
                <span>Full name</span>
                <input
                  name="name"
                  value={form.name}
                  onChange={onChange}
                  placeholder="e.g. Jordan Lee"
                  maxLength="120"
                  required
                  disabled={saving}
                />
              </label>
              <label className="form-field">
                <span>Age</span>
                <input
                  name="age"
                  type="number"
                  min="1"
                  max="120"
                  step="1"
                  value={form.age}
                  onChange={onChange}
                  placeholder="e.g. 29"
                  required
                  disabled={saving}
                />
              </label>
              <label className="form-field">
                <span>Department</span>
                <input
                  name="department"
                  value={form.department}
                  onChange={onChange}
                  placeholder="e.g. Engineering"
                  maxLength="120"
                  required
                  disabled={saving}
                />
              </label>
              <label className="form-field">
                <span>Salary</span>
                <input
                  name="salary"
                  type="number"
                  min="0"
                  step="0.01"
                  value={form.salary}
                  onChange={onChange}
                  placeholder="e.g. 65000"
                  required
                  disabled={saving}
                />
              </label>
            </div>
            <div className="form-actions">
              <button className="primary-button" type="submit" disabled={saving}>
                {saving ? (
                  <>
                    <span className="button-spinner" aria-hidden="true" />
                    Saving...
                  </>
                ) : editingId !== null ? (
                  "Save changes"
                ) : (
                  "Add employee"
                )}
              </button>
              {editingId !== null && (
                <button
                  className="secondary-button"
                  type="button"
                  onClick={resetForm}
                  disabled={saving}
                >
                  Cancel
                </button>
              )}
            </div>
          </form>
        </section>
        <footer className="page-footer">
          <span>PeopleDesk</span>
          <span>Employee directory management</span>
        </footer>
      </section>
    </main>
  );
}
