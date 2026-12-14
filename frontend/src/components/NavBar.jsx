import { useState } from "react";
import { NavLink } from "react-router-dom";
import ApiStatus from "./ApiStatus";
import { useTheme } from "../context/ThemeContext";

const LINKS = [
  ["/upload", "Upload"],
  ["/review", "Review"],
  ["/schedule", "Schedule"],
  ["/disruptions", "Disruptions"],
  ["/explain", "Explain"],
];

export default function NavBar() {
  const [open, setOpen] = useState(false);
  const { theme, toggle } = useTheme();

  return (
    <nav className="navbar navbar-expand-lg bg-body-tertiary border-bottom">
      <div className="container">
        <NavLink className="navbar-brand d-flex align-items-center" to="/upload"
          onClick={() => setOpen(false)}>
          <span className="brand-mark" aria-hidden="true">OP</span>
          OpsPilot
        </NavLink>
        <ApiStatus />
        <button
          type="button"
          className="btn btn-outline-secondary ms-3"
          onClick={toggle}
          aria-label={`Switch to ${theme === "light" ? "dark" : "light"} theme`}
        >
          {theme === "light" ? "Dark" : "Light"}
        </button>
        <button
          type="button"
          className="navbar-toggler ms-2"
          aria-label="Toggle menu"
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          <span className="navbar-toggler-icon" />
        </button>
        <div className={`collapse navbar-collapse ${open ? "show" : ""}`}>
          <ul className="navbar-nav ms-auto">
            {LINKS.map(([path, label]) => (
              <li className="nav-item" key={path}>
                <NavLink
                  to={path}
                  className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
                  onClick={() => setOpen(false)}
                >
                  {label}
                </NavLink>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </nav>
  );
}
