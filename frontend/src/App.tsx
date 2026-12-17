import { useEffect, useState, type FormEvent } from "react";
import "./App.css";
import WorkOrders from "./WorkOrders";
import DispatchBoard from "./DispatchBoard";
import TechnicianView from "./TechnicianView";
import InvoiceManager from "./InvoiceManager";
import Dashboard from "./Dashboard";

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

type SelectedCustomer = {
  id: number;
  name: string;
};

function App() {
  // Customer state
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [search, setSearch] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);

  // Service location state
  const [selectedCustomer, setSelectedCustomer] =
    useState<SelectedCustomer | null>(null);
  const [locationAddress, setLocationAddress] = useState("");
  const [editingLocationId, setEditingLocationId] =
    useState<number | null>(null);
  const [locationSaving, setLocationSaving] = useState(false);

  // Load customers from Django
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

  // Customer editing
  function startEditing(customer: Customer) {
    setEditingId(customer.id);
    setName(customer.name);
    setEmail(customer.email || "");
    setPhone(customer.phone || "");
    setError("");
  }

  function cancelEditing() {
    setEditingId(null);
    setName("");
    setEmail("");
    setPhone("");
  }

  // Create or update customer
  async function saveCustomer(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      const isEditing = editingId !== null;

      const url = isEditing
        ? `${API_URL}/customers/${editingId}/`
        : `${API_URL}/customers/`;

      const response = await fetch(url, {
        method: isEditing ? "PATCH" : "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          name: name.trim(),
          email: email.trim() || null,
          phone: phone.trim(),
        }),
      });

      if (!response.ok) {
        throw new Error("Failed to save customer");
      }

      cancelEditing();
      await loadCustomers(search);
    } catch {
      setError("Unable to save customer. Check the information.");
    } finally {
      setLoading(false);
    }
  }

  // Delete customer
  async function deleteCustomer(customer: Customer) {
    const confirmed = window.confirm(
      `Are you sure you want to delete ${customer.name}?`
    );

    if (!confirmed) return;

    try {
      setError("");

      const response = await fetch(
        `${API_URL}/customers/${customer.id}/`,
        { method: "DELETE" }
      );

      if (!response.ok) {
        throw new Error("Failed to delete customer");
      }

      if (editingId === customer.id) {
        cancelEditing();
      }

      if (selectedCustomer?.id === customer.id) {
        closeLocationForm();
      }

      await loadCustomers(search);
    } catch {
      setError("Unable to delete customer.");
    }
  }

  // Open the Add or Edit Location form
  function openLocationForm(
    customer: Customer,
    location?: ServiceLocation
  ) {
    setSelectedCustomer({
      id: customer.id,
      name: customer.name,
    });

    setEditingLocationId(location?.id ?? null);
    setLocationAddress(location?.address ?? "");
    setError("");
  }

  // Close and reset the location form
  function closeLocationForm() {
    setSelectedCustomer(null);
    setEditingLocationId(null);
    setLocationAddress("");
  }

  // Create or update service location
  async function saveLocation(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();

    if (!selectedCustomer || !locationAddress.trim()) {
      return;
    }

    setLocationSaving(true);
    setError("");

    try {
      const baseUrl =
        `${API_URL}/customers/${selectedCustomer.id}/locations/`;

      const isEditing = editingLocationId !== null;

      const url = isEditing
        ? `${baseUrl}${editingLocationId}/`
        : baseUrl;

      const response = await fetch(url, {
        method: isEditing ? "PATCH" : "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          address: locationAddress.trim(),
        }),
      });

      if (!response.ok) {
        throw new Error("Failed to save service location");
      }

      closeLocationForm();
      await loadCustomers(search);
    } catch {
      setError("Unable to save service location.");
    } finally {
      setLocationSaving(false);
    }
  }

  // Delete an individual service location
  async function deleteLocation(
    customer: Customer,
    location: ServiceLocation
  ) {
    const confirmed = window.confirm(
      `Delete service location: ${location.address}?`
    );

    if (!confirmed) return;

    try {
      setError("");

      const response = await fetch(
        `${API_URL}/customers/${customer.id}/locations/${location.id}/`,
        { method: "DELETE" }
      );

      if (!response.ok) {
        throw new Error("Failed to delete service location");
      }

      if (
        selectedCustomer?.id === customer.id &&
        editingLocationId === location.id
      ) {
        closeLocationForm();
      }

      await loadCustomers(search);
    } catch {
      setError("Unable to delete service location.");
    }
  }

  return (
    <main className="container">
      <header>
        <h1>Field Service Management</h1>
        <p>Customer Management</p>
      </header>

      {/* Customer form */}
      <section className="panel">
        <h2>
          {editingId !== null ? "Edit Customer" : "Add Customer"}
        </h2>

        <form onSubmit={saveCustomer}>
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
            {loading
              ? "Saving..."
              : editingId !== null
              ? "Save Changes"
              : "Add Customer"}
          </button>

          {editingId !== null && (
            <button type="button" onClick={cancelEditing}>
              Cancel
            </button>
          )}
        </form>
      </section>

      {/* Service location form */}
      {selectedCustomer && (
        <section className="panel">
          <h2>
            {editingLocationId !== null
              ? "Edit Service Location"
              : "Add Service Location"}
          </h2>

          <p>Customer: {selectedCustomer.name}</p>

          <form onSubmit={saveLocation}>
            <input
              placeholder="Service address"
              value={locationAddress}
              onChange={(e) =>
                setLocationAddress(e.target.value)
              }
              required
            />

            <button type="submit" disabled={locationSaving}>
              {locationSaving
                ? "Saving..."
                : editingLocationId !== null
                ? "Save Address"
                : "Add Location"}
            </button>

            <button
              type="button"
              className="secondary-button"
              onClick={closeLocationForm}
              disabled={locationSaving}
            >
              Cancel
            </button>
          </form>
        </section>
      )}

      {/* Customer table */}
      <section className="panel">
        <h2>Customers</h2>

        <input
          placeholder="Search customers..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />

        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}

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
                    {customer.service_locations.map((location) => (
                      <div
                        key={location.id}
                        className="location-entry"
                      >
                        <span>{location.address}</span>

                        <div className="action-buttons">
                          <button
                            type="button"
                            className="secondary-button"
                            onClick={() =>
                              openLocationForm(customer, location)
                            }
                          >
                            Edit Address
                          </button>

                          <button
                            type="button"
                            className="delete-button"
                            onClick={() =>
                              deleteLocation(customer, location)
                            }
                          >
                            Delete Address
                          </button>
                        </div>
                      </div>
                    ))}

                    {customer.service_locations.length === 0 && (
                      <p>No locations</p>
                    )}

                    <button
                      type="button"
                      onClick={() => openLocationForm(customer)}
                    >
                      + Add Location
                    </button>
                  </td>

                  <td>
                    <div className="action-buttons">
                      <button
                        type="button"
                        onClick={() => startEditing(customer)}
                      >
                        Edit
                      </button>

                      <button
                        type="button"
                        className="delete-button"
                        onClick={() => deleteCustomer(customer)}
                      >
                        Delete
                      </button>
                    </div>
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
      {/* Work Orders */}
      <WorkOrders />
      <DispatchBoard />
      <TechnicianView />
      <InvoiceManager />
      <Dashboard />
    </main>
  );
}

export default App;
