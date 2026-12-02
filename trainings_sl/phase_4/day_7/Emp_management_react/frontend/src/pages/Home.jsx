import { Link } from "react-router-dom";
<title>Employee Management System</title>   
function Home() {
  return (
    <main className="home">
      <section className="home-intro" aria-labelledby="home-title">
        <h1 id="home-title">Employee Management System</h1>
        <p>Manage your team in one place. Add employees or browse your directory.</p>
      </section>

      <section className="home-cards" aria-label="Employee management actions">
        <Link className="card" to="/add-employee">
          <h2>Add Employee</h2>
          <p>Create a new employee record.</p>
          <span className="card-action">Add an employee &rarr;</span>
        </Link>

        <Link className="card" to="/employees">
          <h2>View Employees</h2>
          <p>Browse the employee directory and their details.</p>
          <span className="card-action">View directory &rarr;</span>
        </Link>
      </section>
    </main>
  );
}

export default Home;