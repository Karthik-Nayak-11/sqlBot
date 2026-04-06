import React from 'react';
import './Navbar.css';

export default function Navbar({ isConnected }) {
  const navItems = [
    { label: 'Schema Explorer', id: 'schema' },
    { label: 'Query History', id: 'history' },
  ];

  return (
    <nav className="navbar" id="main-navbar">
      <div className="navbar-left">
        <div className="navbar-logo">
          <span className="logo-icon">◆</span>
          <span className="logo-text">SQL AI workbench</span>
        </div>
        <div className="navbar-nav">
          <button className="nav-item nav-item--active" id="nav-sql-chatbot">
            SQL Chatbot
          </button>
        </div>
      </div>
      <div className="navbar-right">
        <div className={`status-indicator ${isConnected ? 'status-indicator--live' : 'status-indicator--offline'}`}>
          <span className="status-dot"></span>
          <span className="status-text">{isConnected ? 'Live' : 'Offline'}</span>
        </div>
      </div>
    </nav>
  );
}
