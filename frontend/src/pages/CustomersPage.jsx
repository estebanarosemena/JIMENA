import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import ErrorMessage from "../components/ErrorMessage.jsx";

export default function CustomersPage() {
  const [customers, setCustomers] = useState([]);
  const [query, setQuery] = useState("");
  const [form, setForm] = useState({ name: "", email: "", phone: "" });
  const [error, setError] = useState(null);

  const load = useCallback(() => {
    api.listCustomers(query).then(setCustomers).catch(setError);
  }, [query]);
  useEffect(load, [load]);

  async function create(event) {
    event.preventDefault();
    setError(null);
    try {
      await api.createCustomer({
        name: form.name,
        email: form.email || null,
        phone: form.phone || null,
      });
      setForm({ name: "", email: "", phone: "" });
      load();
    } catch (err) {
      setError(err);
    }
  }

  async function remove(customer) {
    setError(null);
    try {
      await api.deleteCustomer(customer.id);
      load();
    } catch (err) {
      setError(err); // e.g. 409: the customer still has appointments
    }
  }

  return (
    <section>
      <h2>Customers</h2>
      <form className="card row" onSubmit={create}>
        <input placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
        <input placeholder="Email" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <input placeholder="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
        <button type="submit">Add customer</button>
      </form>
      <ErrorMessage error={error} />
      <input className="search" placeholder="Search by name or email" value={query} onChange={(e) => setQuery(e.target.value)} />
      <table>
        <thead>
          <tr><th>Name</th><th>Email</th><th>Phone</th><th /></tr>
        </thead>
        <tbody>
          {customers.map((c) => (
            <tr key={c.id}>
              <td>{c.name}</td><td>{c.email}</td><td>{c.phone}</td>
              <td><button onClick={() => remove(c)}>Delete</button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
