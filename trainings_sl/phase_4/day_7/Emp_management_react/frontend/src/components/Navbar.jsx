import { Link } from "react-router-dom";

function Navbar() {
  return (
    <nav className="navbar">
      <h2>Employee Management</h2>

      <div>
        <Link to="/">Home</Link>
        <Link to="/add-employee">Add Employee</Link>
        <Link to="/employees">Get Employees</Link>
      </div>
    </nav>
  );
}

export default Navbar;