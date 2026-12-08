import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import ErrorMessage from "../components/ErrorMessage.jsx";

const EMPTY = { name: "", email: "", phone: "" };

export default function CustomersPage() {
  const [query, setQuery] = useState("");
  const [customers, setCustomers] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState(null);

  const load = useCallback(() => {
    api.get("/customers", { q: query }).then(setCustomers).catch(setError);
  }, [query]);

  useEffect(() => {
    load();
  }, [load]);

  async function create(event) {
    event.preventDefault();
    setError(null);
    try {
      // Empty optional fields are sent as null, not as "".
      await api.post("/customers", {
        name: form.name,
        email: form.email || null,
        phone: form.phone || null,
      });
      setForm(EMPTY);
      load();
    } catch (err) {
      setError(err);
    }
  }

  async function remove(id) {
    setError(null);
    try {
      await api.delete(`/customers/${id}`);
      load();
    } catch (err) {
      setError(err);
    }
  }

  const input = (field, placeholder) => (
    <input
      placeholder={placeholder}
      value={form[field]}
      onChange={(e) => setForm({ ...form, [field]: e.target.value })}
    />
  );

  return (
    <section>
      <h2>Customers</h2>
      <input placeholder="Search by name, email or phone" value={query} onChange={(e) => setQuery(e.target.value)} />
      <form className="card row" onSubmit={create}>
        {input("name", "Name")}
        {input("email", "Email")}
        {input("phone", "Phone")}
        <button type="submit">Add customer</button>
      </form>
      <ErrorMessage error={error} />
      <table>
        <thead>
          <tr><th>Name</th><th>Email</th><th>Phone</th><th /></tr>
        </thead>
        <tbody>
          {customers.map((c) => (
            <tr key={c.id}>
              <td>{c.name}</td>
              <td>{c.email}</td>
              <td>{c.phone}</td>
              <td><button onClick={() => remove(c.id)}>Delete</button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
