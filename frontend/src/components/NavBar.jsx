import { useAuth } from "../auth/AuthContext.jsx";

const PAGES = [
  ["appointments", "Schedule"],
  ["customers", "Customers"],
  ["services", "Services"],
];

export default function NavBar({ page, onNavigate }) {
  const { user, logout } = useAuth();
  return (
    <header className="navbar">
      <strong>Appointment Manager</strong>
      <nav>
        {PAGES.map(([key, label]) => (
          <button key={key} className={page === key ? "active" : ""} onClick={() => onNavigate(key)}>
            {label}
          </button>
        ))}
      </nav>
      <span>
        {user.username} ({user.role}) <button onClick={logout}>Log out</button>
      </span>
    </header>
  );
}
