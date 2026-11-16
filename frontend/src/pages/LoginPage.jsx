import { useState } from "react";
import ErrorMessage from "../components/ErrorMessage.jsx";
import { useAuth } from "../auth/AuthContext.jsx";

export default function LoginPage() {
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);

  async function submit(event) {
    event.preventDefault();
    setError(null);
    try {
      await login(username, password);
    } catch (err) {
      setError(err);
    }
  }

  return (
    <form className="card login" onSubmit={submit}>
      <h1>Appointment Manager</h1>
      <label>
        Username
        <input value={username} onChange={(e) => setUsername(e.target.value)} autoFocus required />
      </label>
      <label>
        Password
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
      </label>
      <ErrorMessage error={error} />
      <button type="submit">Log in</button>
    </form>
  );
}
