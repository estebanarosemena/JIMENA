import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";

export default function ServicesPage() {
  const { isAdmin } = useAuth();
  const [services, setServices] = useState([]);
  const [form, setForm] = useState({ name: "", duration_minutes: 30 });
  const [error, setError] = useState(null);

  const load = useCallback(() => {
    api.get("/services").then(setServices).catch(setError);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function create(event) {
    event.preventDefault();
    setError(null);
    try {
      await api.post("/services", { ...form, duration_minutes: Number(form.duration_minutes) });
      setForm({ name: "", duration_minutes: 30 });
      load();
    } catch (err) {
      setError(err);
    }
  }

  async function remove(id) {
    setError(null);
    try {
      await api.delete(`/services/${id}`);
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
          <input placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <input
            type="number"
            min="5"
            max="480"
            value={form.duration_minutes}
            onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })}
          />
          <button type="submit">Add service</button>
        </form>
      )}
      <ErrorMessage error={error} />
      <table>
        <thead>
          <tr><th>Name</th><th>Duration (min)</th>{isAdmin && <th />}</tr>
        </thead>
        <tbody>
          {services.map((s) => (
            <tr key={s.id}>
              <td>{s.name}</td>
              <td>{s.duration_minutes}</td>
              {isAdmin && <td><button onClick={() => remove(s.id)}>Delete</button></td>}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
