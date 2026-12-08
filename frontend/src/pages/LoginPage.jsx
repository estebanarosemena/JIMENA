import { useState } from "react";
import { useAuth } from "../auth/AuthContext.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";

export default function LoginPage() {
  const { login } = useAuth();
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState(null);

  async function submit(event) {
    event.preventDefault();
    setError(null);
    try {
      await login(form.username, form.password);
    } catch (err) {
      setError(err);
    }
  }

  return (
    <form className="card login" onSubmit={submit}>
      <h1>Appointment Manager</h1>
      <label>
        Username
        <input
          value={form.username}
          onChange={(e) => setForm({ ...form, username: e.target.value })}
          autoFocus
        />
      </label>
      <label>
        Password
        <input
          type="password"
          value={form.password}
          onChange={(e) => setForm({ ...form, password: e.target.value })}
        />
      </label>
      <ErrorMessage error={error} />
      <button type="submit">Log in</button>
    </form>
  );
}
