import { useAuth } from "../auth/AuthContext.jsx";

const PAGES = [
  { id: "agenda", label: "Agenda" },
  { id: "customers", label: "Customers" },
  { id: "services", label: "Services" },
];

export default function NavBar({ page, onNavigate }) {
  const { user, logout } = useAuth();
  return (
    <nav className="navbar">
      <strong>JIMENA</strong>
      {PAGES.map((p) => (
        <button
          key={p.id}
          className={p.id === page ? "active" : ""}
          onClick={() => onNavigate(p.id)}
        >
          {p.label}
        </button>
      ))}
      <span className="spacer" />
      <span>
        {user.username} ({user.role})
      </span>
      <button onClick={logout}>Log out</button>
    </nav>
  );
}
