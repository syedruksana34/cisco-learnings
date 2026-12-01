
import React, { useState } from 'react';
import './app.css';
import ContactUs from './components/contactus.jsx';
import Home from './components/home.jsx';
import Login from './components/login.jsx';
import Signup from './components/signup.jsx';

const pages = {
  Home: <Home />,
  Login: <Login />,
  Signup: <Signup />,
  'Contact us': <ContactUs />,
};

function App() {
  const [activePage, setActivePage] = useState('Home');

  return (
    <div className="app-shell">
      <header className="app-header">
        <p className="app-title">React App</p>
        <nav aria-label="Main navigation">
          {Object.keys(pages).map((page) => (
            <button
              aria-current={activePage === page ? 'page' : undefined}
              className={activePage === page ? 'nav-button active' : 'nav-button'}
              key={page}
              onClick={() => setActivePage(page)}
              type="button"
            >
              {page}
            </button>
          ))}
        </nav>
      </header>
      <div className="page-content">{pages[activePage]}</div>
    </div>
  );
}

export default App;
