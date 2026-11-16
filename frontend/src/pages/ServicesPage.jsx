import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";

export default function ServicesPage() {
  const { user } = useAuth();
  const isAdmin = user.role === "admin";
  const [services, setServices] = useState([]);
  const [form, setForm] = useState({ name: "", description: "", duration_minutes: 30 });
  const [error, setError] = useState(null);

  const load = useCallback(() => {
    api.listServices().then(setServices).catch(setError);
  }, []);
  useEffect(load, [load]);

  async function create(event) {
    event.preventDefault();
    setError(null);
    try {
      await api.createService({ ...form, duration_minutes: Number(form.duration_minutes), description: form.description || null });
      setForm({ name: "", description: "", duration_minutes: 30 });
      load();
    } catch (err) {
      setError(err);
    }
  }

  async function remove(service) {
    setError(null);
    try {
      await api.deleteService(service.id);
      load();
    } catch (err) {
      setError(err);
    }
  }

  return (
    <section>
      <h2>Services</h2>
      {isAdmin && (
        <form className="card row" onSubmit={create}>
          <input placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          <input placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <input type="number" min="5" max="480" value={form.duration_minutes} onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })} required />
          <button type="submit">Add service</button>
        </form>
      )}
      <ErrorMessage error={error} />
      <table>
        <thead>
          <tr><th>Name</th><th>Description</th><th>Minutes</th><th>Active</th><th /></tr>
        </thead>
        <tbody>
          {services.map((s) => (
            <tr key={s.id}>
              <td>{s.name}</td><td>{s.description}</td><td>{s.duration_minutes}</td><td>{s.active ? "Yes" : "No"}</td>
              <td>{isAdmin && <button onClick={() => remove(s)}>Delete</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
