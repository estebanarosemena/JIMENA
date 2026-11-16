import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import ErrorMessage from "../components/ErrorMessage.jsx";

const startOfDay = (value) => new Date(`${value}T00:00:00`);
const today = () => new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD in local time

export default function AppointmentsPage() {
  const [day, setDay] = useState(today());
  const [appointments, setAppointments] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [services, setServices] = useState([]);
  const [resources, setResources] = useState([]);
  const [form, setForm] = useState({ customer_id: "", service_id: "", resource_id: "", start: "" });
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([api.listCustomers(), api.listServices(), api.listResources()])
      .then(([c, s, r]) => {
        setCustomers(c);
        setServices(s.filter((item) => item.active));
        setResources(r.filter((item) => item.active));
      })
      .catch(setError);
  }, []);

  const load = useCallback(() => {
    const from = startOfDay(day);
    const to = new Date(from);
    to.setDate(to.getDate() + 1);
    api
      .listAppointments({ date_from: from.toISOString(), date_to: to.toISOString() })
      .then(setAppointments)
      .catch(setError);
  }, [day]);
  useEffect(load, [load]);

  async function create(event) {
    event.preventDefault();
    setError(null);
    try {
      await api.createAppointment({
        customer_id: Number(form.customer_id),
        service_id: Number(form.service_id),
        resource_id: Number(form.resource_id),
        start_time: new Date(form.start).toISOString(), // always sent with an explicit offset
      });
      load();
    } catch (err) {
      setError(err); // a 409 shows the "already booked" message from the backend
    }
  }

  async function cancel(appointment) {
    setError(null);
    try {
      await api.cancelAppointment(appointment.id);
      load();
    } catch (err) {
      setError(err);
    }
  }

  const name = (list, id) => list.find((item) => item.id === id)?.name ?? `#${id}`;
  const select = (key, label, items) => (
    <select value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} required>
      <option value="">{label}</option>
      {items.map((item) => (
        <option key={item.id} value={item.id}>{item.name}</option>
      ))}
    </select>
  );

  return (
    <section>
      <h2>Schedule</h2>
      <form className="card row" onSubmit={create}>
        {select("customer_id", "Customer", customers)}
        {select("service_id", "Service", services)}
        {select("resource_id", "Resource", resources)}
        <input type="datetime-local" value={form.start} onChange={(e) => setForm({ ...form, start: e.target.value })} required />
        <button type="submit">Book</button>
      </form>
      <ErrorMessage error={error} />
      <label>
        Day <input type="date" value={day} onChange={(e) => setDay(e.target.value)} />
      </label>
      <table>
        <thead>
          <tr><th>Time</th><th>Customer</th><th>Service</th><th>Resource</th><th>Status</th><th /></tr>
        </thead>
        <tbody>
          {appointments.map((a) => (
            <tr key={a.id} className={a.status}>
              <td>
                {new Date(a.start_time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                {" - "}
                {new Date(a.end_time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
              </td>
              <td>{name(customers, a.customer_id)}</td>
              <td>{name(services, a.service_id)}</td>
              <td>{name(resources, a.resource_id)}</td>
              <td>{a.status}</td>
              <td>{a.status === "confirmed" && <button onClick={() => cancel(a)}>Cancel</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
