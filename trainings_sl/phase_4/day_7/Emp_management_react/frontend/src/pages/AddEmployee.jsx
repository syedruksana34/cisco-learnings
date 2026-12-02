import { useState } from "react";
import axios from "axios";

const DESIGNATIONS = [
  "Manager",
  "Software Engineer",
  "Senior Software Engineer",
  "HR Executive",
  "Accountant",
  "Other"
];

function AddEmployee() {
  const [employee, setEmployee] = useState({
    full_name: "",
    email: "",
    designation: "",
    salary: ""
  });

  const handleChange = (e) => {
    setEmployee({
      ...employee,
      [e.target.name]: e.target.value
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    try {
      const response = await axios.post(
        "http://127.0.0.1:8000/employees",
        {
          ...employee,
          full_name: employee.full_name.trim(),
          email: employee.email.trim(),
          salary: Number(employee.salary)
        }
      );

      alert(response.data.message);

      setEmployee({
        full_name: "",
        email: "",
        designation: "",
        salary: ""
      });

    } catch (error) {
      const details = error.response?.data?.detail;
      const message = Array.isArray(details)
        ? details.map(({ loc, msg }) => `${loc?.at(-1) ?? "Employee"}: ${msg}`).join("\n")
        : details || "Something went wrong";
      alert(message);
    }
  };

  return (
    <div className="form-container">
      <h1>Add Employee</h1>

      <form onSubmit={handleSubmit}>
        <input name="full_name" placeholder="Full Name" pattern=".*\\S.*"
          title="Enter a name that is not only spaces."
          value={employee.full_name} onChange={handleChange} required />

        <input name="email" type="email" placeholder="Email"
          value={employee.email} onChange={handleChange} required />

        <select name="designation" value={employee.designation}
          onChange={handleChange} required>
          <option value="" disabled>Select Designation</option>
          {DESIGNATIONS.map(designation => (
            <option key={designation} value={designation}>{designation}</option>
          ))}
        </select>

        <input name="salary" type="number" placeholder="Salary" min="0" step="0.01"
          value={employee.salary} onChange={handleChange} required />

        <button type="submit">Add Employee</button>
      </form>
    </div>
  );
}

export default AddEmployee;