import { useEffect, useState } from "react";
import axios from "axios";

const API_URL = "http://127.0.0.1:8000/employees";
const DESIGNATIONS = [
  "Manager",
  "Software Engineer",
  "Senior Software Engineer",
  "HR Executive",
  "Accountant",
  "Other"
];

function getErrorMessage(error) {
  const details = error.response?.data?.detail;
  return Array.isArray(details)
    ? details.map(({ loc, msg }) => `${loc?.at(-1) ?? "Employee"}: ${msg}`).join("\n")
    : details || "Something went wrong";
}

function GetEmployees() {
  const [employees, setEmployees] = useState([]);
  const [editingId, setEditingId] = useState(null);
  const [editForm, setEditForm] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    const fetchEmployees = async () => {
      try {
        const response = await axios.get(API_URL);
        setEmployees(response.data);
      } catch (requestError) {
        setError(`Could not load employees: ${getErrorMessage(requestError)}`);
      } finally {
        setLoading(false);
      }
    };

    fetchEmployees();
  }, []);

  const startEditing = (employee) => {
    const currentDesignation = employee.designation || employee.job_title || employee.department;
    setEditingId(employee._id);
    setEditForm({
      full_name: employee.full_name,
      email: employee.email,
      designation: currentDesignation || "Other",
      salary: String(employee.salary)
    });
    setError("");
    setNotice("");
  };

  const handleEditChange = (event) => {
    setEditForm({
      ...editForm,
      [event.target.name]: event.target.value
    });
  };

  const saveEmployee = async (employeeId) => {
    const employee = {
      ...editForm,
      full_name: editForm.full_name.trim(),
      email: editForm.email.trim(),
      salary: Number(editForm.salary)
    };

    if (!employee.full_name || !employee.email || !employee.designation
        || !Number.isFinite(employee.salary) || employee.salary < 0) {
      setError("Enter all employee details and a non-negative salary.");
      return;
    }

    setError("");
    setNotice("");
    try {
      const response = await axios.put(`${API_URL}/${employeeId}`, employee);
      setEmployees(current => current.map(item => (
        item._id === employeeId ? { ...item, ...employee } : item
      )));
      setEditingId(null);
      setEditForm(null);
      setError("");
      setNotice(response.data.message);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    }
  };

  const deleteEmployee = async (employee) => {
    if (!window.confirm(`Delete ${employee.full_name}?`)) {
      return;
    }

    setError("");
    setNotice("");
    try {
      const response = await axios.delete(`${API_URL}/${employee._id}`);
      setEmployees(current => current.filter(item => item._id !== employee._id));
      if (editingId === employee._id) {
        setEditingId(null);
        setEditForm(null);
      }
      setError("");
      setNotice(response.data.message);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    }
  };

  return (
    <div className="table-container">
      <h1>Employee List</h1>
      {error && <p className="employee-message error" role="alert">{error}</p>}
      {notice && <p className="employee-message success" role="status">{notice}</p>}

      <table className="employee-table">
        <thead>
          <tr>
            <th>Name</th>
            <th>Email</th>
            <th>Designation</th>
            <th>Salary</th>
            <th>Actions</th>
          </tr>
        </thead>

        <tbody>
          {loading && (
            <tr><td colSpan="5">Loading employees...</td></tr>
          )}
          {!loading && !error && employees.length === 0 && (
            <tr><td colSpan="5">No employees found.</td></tr>
          )}
          {!loading && employees.map(employee => (
            <tr key={employee._id}>
              {editingId === employee._id ? (
                <>
                  <td>
                    <input
                      aria-label="Employee name"
                      name="full_name"
                      value={editForm.full_name}
                      onChange={handleEditChange}
                      required
                    />
                  </td>
                  <td>
                    <input
                      aria-label="Employee email"
                      name="email"
                      type="email"
                      value={editForm.email}
                      onChange={handleEditChange}
                      required
                    />
                  </td>
                  <td>
                    <select
                      aria-label="Employee designation"
                      name="designation"
                      value={editForm.designation}
                      onChange={handleEditChange}
                      required
                    >
                      {!DESIGNATIONS.includes(editForm.designation) && (
                        <option value={editForm.designation}>
                          {editForm.designation} (existing)
                        </option>
                      )}
                      {DESIGNATIONS.map(designation => (
                        <option key={designation} value={designation}>{designation}</option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <input
                      aria-label="Employee salary"
                      name="salary"
                      type="number"
                      min="0"
                      step="0.01"
                      value={editForm.salary}
                      onChange={handleEditChange}
                      required
                    />
                  </td>
                  <td>
                    <div className="employee-actions">
                      <button type="button" onClick={() => saveEmployee(employee._id)}>
                        Save
                      </button>
                      <button
                        type="button"
                        className="button-secondary"
                        onClick={() => {
                          setEditingId(null);
                          setEditForm(null);
                          setError("");
                        }}
                      >
                        Cancel
                      </button>
                    </div>
                  </td>
                </>
              ) : (
                <>
                  <td>{employee.full_name}</td>
                  <td>{employee.email}</td>
                  <td>{employee.designation || employee.job_title || employee.department || "—"}</td>
                  <td>{employee.salary}</td>
                  <td>
                    <div className="employee-actions">
                      <button type="button" onClick={() => startEditing(employee)}>
                        Edit
                      </button>
                      <button
                        type="button"
                        className="button-danger"
                        onClick={() => deleteEmployee(employee)}
                      >
                        Delete
                      </button>
                    </div>
                  </td>
                </>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default GetEmployees;
