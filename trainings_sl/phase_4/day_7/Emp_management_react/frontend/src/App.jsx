import { BrowserRouter, Routes, Route } from "react-router-dom";
import Navbar from "./components/Navbar";
import Home from "./pages/Home";
import AddEmployee from "./pages/AddEmployee";
import GetEmployees from "./pages/GetEmployees";
import "./App.css";

function App() {
  return (
    <BrowserRouter>
      <Navbar />

      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/add-employee" element={<AddEmployee />} />
        <Route path="/employees" element={<GetEmployees />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;