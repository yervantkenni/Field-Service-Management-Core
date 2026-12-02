
import { useEffect, useState } from "react";
import "./App.css";

const API_URL =
  import.meta.env.VITE_API_URL || "http://localhost:8000";

type ServiceLocation = {
  id: number;
  address: string;
};

type Customer = {
  id: number;
  name: string;
  email: string | null;
  phone: string;
  service_locations: ServiceLocation[];
};

function App() {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [search, setSearch] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function loadCustomers(query = "") {
    try {
      setError("");

      const response = await fetch(
        `${API_URL}/customers/?search=${encodeURIComponent(query)}`
      );

      if (!response.ok) {
        throw new Error("Failed to load customers");
      }

      const data: Customer[] = await response.json();
      setCustomers(data);
    } catch {
      setError("Unable to load customers.");
    }
  }

  useEffect(() => {
    loadCustomers(search);
  }, [search]);

  async function addCustomer(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_URL}/customers/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          name,
          email: email || null,
          phone,
        }),
      });

      if (!response.ok) {
        throw new Error("Failed to create customer");
      }

      setName("");
      setEmail("");
      setPhone("");

      await loadCustomers(search);
    } catch {
      setError("Unable to create customer. Check the information.");
    } finally {
      setLoading(false);
    }
  }

async function deleteCustomer(customer: Customer) {
  const confirmed = window.confirm(
    `Are you sure you want to delete ${customer.name}?`
  );

  if (!confirmed) return;

  try {
    setError("");

    const response = await fetch(
      `${API_URL}/customers/${customer.id}/`,
      {
        method: "DELETE",
      }
    );

    if (!response.ok) {
      throw new Error("Failed to delete customer");
    }

    await loadCustomers(search);
  } catch {
    setError("Unable to delete customer.");
  }
}

  return (
    <main className="container">
      <header>
        <h1>Field Service Management</h1>
        <p>Customer Management</p>
      </header>

      <section className="panel">
        <h2>Add Customer</h2>

        <form onSubmit={addCustomer}>
          <input
            placeholder="Customer name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />

          <input
            type="email"
            placeholder="Email address"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />

          <input
            placeholder="Phone number"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
          />

          <button type="submit" disabled={loading}>
            {loading ? "Saving..." : "Add Customer"}
          </button>
        </form>
      </section>

      <section className="panel">
        <h2>Customers</h2>

        <input
          placeholder="Search customers..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />

        {error && <p role="alert" className="error">{error}</p>}

        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Email</th>
                <th>Phone</th>
                <th>Service Locations</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>
              {customers.map((customer) => (
                <tr key={customer.id}>
                  <td>{customer.name}</td>
                  <td>{customer.email || "—"}</td>
                  <td>{customer.phone || "—"}</td>
                  <td>
                    {customer.service_locations.length > 0
                      ? customer.service_locations
                          .map((location) => location.address)
                          .join(", ")
                      : "No locations"}
                  </td>
                  <td>
                    <button
                    type="button"
                    onClick={() => deleteCustomer(customer)}
                    >
                      Delete
                    </button>
                    </td>

                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {customers.length === 0 && !error && (
          <p>No customers found.</p>
        )}
      </section>
    </main>
  );
}

export default App;
