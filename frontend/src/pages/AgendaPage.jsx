import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import ErrorMessage from "../components/ErrorMessage.jsx";

const today = () => new Date().toISOString().slice(0, 10);

// Local "YYYY-MM-DD" + "HH:MM" -> ISO string with the browser's UTC offset (BR-10).
function toIsoWithOffset(date, time) {
  return new Date(`${date}T${time}:00`).toISOString();
}

function dayRange(date) {
  const start = new Date(`${date}T00:00:00`);
  const end = new Date(start);
  end.setDate(end.getDate() + 1);
  return { date_from: start.toISOString(), date_to: end.toISOString() };
}

const hhmm = (iso) => new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

export default function AgendaPage() {
  const [day, setDay] = useState(today());
  const [appointments, setAppointments] = useState([]);
  const [lookups, setLookups] = useState({ customers: [], services: [], resources: [] });
  const [form, setForm] = useState({ customer_id: "", service_id: "", resource_id: "", time: "09:00" });
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    try {
      setAppointments(await api.get("/appointments", dayRange(day)));
    } catch (err) {
      setError(err);
    }
  }, [day]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    Promise.all([api.get("/customers"), api.get("/services"), api.get("/resources")])
      .then(([customers, services, resources]) => setLookups({ customers, services, resources }))
      .catch(setError);
  }, []);

  const nameOf = (list, id) => list.find((x) => x.id === id)?.name ?? `#${id}`;

  async function book(event) {
    event.preventDefault();
    setError(null);
    try {
      await api.post("/appointments", {
        customer_id: Number(form.customer_id),
        service_id: Number(form.service_id),
        resource_id: Number(form.resource_id),
        start_time: toIsoWithOffset(day, form.time),
      });
      await load();
    } catch (err) {
      setError(err);
    }
  }

  async function cancel(id) {
    setError(null);
    try {
      await api.post(`/appointments/${id}/cancel`);
      await load();
    } catch (err) {
      setError(err);
    }
  }

  const select = (field, list) => (
    <select value={form[field]} onChange={(e) => setForm({ ...form, [field]: e.target.value })} required>
      <option value="">Choose...</option>
      {list.map((x) => (
        <option key={x.id} value={x.id}>
          {x.name}
        </option>
      ))}
    </select>
  );

  return (
    <section>
      <h2>
        Agenda for <input type="date" value={day} onChange={(e) => setDay(e.target.value)} />
      </h2>
      <form className="card row" onSubmit={book}>
        {select("customer_id", lookups.customers)}
        {select("service_id", lookups.services)}
        {select("resource_id", lookups.resources)}
        <input type="time" value={form.time} onChange={(e) => setForm({ ...form, time: e.target.value })} />
        <button type="submit">Book</button>
      </form>
      <ErrorMessage error={error} />
      <table>
        <thead>
          <tr>
            <th>Time</th><th>Customer</th><th>Service</th><th>Resource</th><th>Status</th><th />
          </tr>
        </thead>
        <tbody>
          {appointments.map((a) => (
            <tr key={a.id} className={a.status}>
              <td>{hhmm(a.start_time)} - {hhmm(a.end_time)}</td>
              <td>{nameOf(lookups.customers, a.customer_id)}</td>
              <td>{nameOf(lookups.services, a.service_id)}</td>
              <td>{nameOf(lookups.resources, a.resource_id)}</td>
              <td>{a.status}</td>
              <td>{a.status === "confirmed" && <button onClick={() => cancel(a.id)}>Cancel</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {appointments.length === 0 && <p>No appointments on this day.</p>}
    </section>
  );
}
