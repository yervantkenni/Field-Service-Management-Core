import { useEffect, useState, type FormEvent } from "react";

const API_URL =
    import.meta.env.VITE_API_URL || "http://localhost:8000";

type ServiceLocation = {
    id: number;
    address: string;
};

type Customer = {
    id: number;
    name: string;
    service_locations: ServiceLocation[];
};


type Job = {
    id: number;
    customer: number;
    customer_name: string;
    service_location: number;
    service_address: string;
    job_type: string;
    description: string;
    priority: string;
    status: string;
};


export default function WorkOrders() {
    const [customers, setCustomers] = useState<Customer[]>([]);
    const [jobs, setJobs] = useState<Job[]>([]);

    const [customerId, setCustomerId] = useState("");
    const [locationId, setLocationId] = useState("");
    const [jobType, setJobType] = useState("");
    const [description, setDescription] = useState("");
    const [priority, setPriority] = useState("normal");

    const [editingJobId, setEditingJobId] = useState<number | null>(null);

    const [search, setSearch] = useState("");
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");
    const [saving, setSaving] = useState(false);
    const [loading, setLoading] = useState(true);

    // Get existing customers and work orders
    useEffect(() => {
        async function loadData() {
            try {
                const [customerResponse, jobResponse] =
                    await Promise.all([
                        fetch(`${API_URL}/customers/`),
                        fetch(`${API_URL}/jobs/`),
                    ]);

                if (!customerResponse.ok || !jobResponse.ok) {
                    throw new Error("Unable to load application data");
                }

                setCustomers(await customerResponse.json());
                setJobs(await jobResponse.json());
            } catch {
                setError("Unable to load customers or work orders.");
            } finally {
                setLoading(false);
            }
        }

        loadData();
    }, []);

    // Find locations belonging to the selected customer
    const selectedCustomer = customers.find(
        (customer) => customer.id === Number(customerId)
    );

    const availableLocations =
        selectedCustomer?.service_locations || [];


    // Refresh the work orders list
    async function loadJobs() {
        const response = await fetch(`${API_URL}/jobs/`);

        if (!response.ok) {
            throw new Error("Unable to refresh work orders");
        }

        setJobs(await response.json());
    }

    // Fill the form with the selected work order's information
    function startEditing(job: Job) {
        setEditingJobId(job.id);

        setCustomerId(String(job.customer));
        setLocationId(String(job.service_location));
        setJobType(job.job_type);
        setDescription(job.description);
        setPriority(job.priority);

        setError("");
        setSuccess("");
    }

    // Reset the form to create a new work order
    function cancelEditing() {
        setEditingJobId(null);
        setCustomerId("");
        setLocationId("");
        setJobType("");
        setDescription("");
        setPriority("normal");
    }
    async function saveJob(e: FormEvent<HTMLFormElement>) {
        e.preventDefault();

        if (!customerId || !locationId) {
            setError("Select a customer and service location.");
            return;
        }

        setSaving(true);
        setError("");
        setSuccess("");

        const isEditing = editingJobId !== null;

        try {
            const url = isEditing
                ? `${API_URL}/jobs/${editingJobId}/`
                : `${API_URL}/jobs/`;

            const response = await fetch(url, {
                method: isEditing ? "PATCH" : "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    customer: Number(customerId),
                    service_location: Number(locationId),
                    job_type: jobType.trim(),
                    description: description.trim(),
                    priority,
                    ...(!isEditing ? { status: "new" } : {}),
                }),
            });

            if (!response.ok) {
                const details = await response.json();
                throw new Error(JSON.stringify(details));
            }

            cancelEditing();

            setSuccess(
                isEditing
                    ? "Work order updated successfully!"
                    : "Work order created successfully!"
            );

            await loadJobs();
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to save work order."
            );
        } finally {
            setSaving(false);
        }
    }

    // Delete a work order after confirmation
    async function deleteJob(job: Job) {
        const confirmed = window.confirm(
            `Are you sure you want to delete work order #${job.id}?`
        );

        if (!confirmed) return;

        try {
            setError("");
            setSuccess("");

            const response = await fetch(
                `${API_URL}/jobs/${job.id}/`,
                {
                    method: "DELETE",
                }
            );

            if (!response.ok) {
                throw new Error("Failed to delete work order");
            }

            if (editingJobId === job.id) {
                cancelEditing();
            }

            setSuccess("Work order deleted successfully!");

            await loadJobs();
        } catch {
            setError("Unable to delete work order.");
        }
    }


    // Filter work orders by customer, type, or description
    const filteredJobs = jobs.filter((job) => {
        const query = search.toLowerCase();

        return (
            job.customer_name.toLowerCase().includes(query) ||
            job.job_type.toLowerCase().includes(query) ||
            job.description.toLowerCase().includes(query)
        );
    });

    return (
        <section className="panel">
            <h2>Work Orders</h2>
            <p>Create and manage customer service jobs.</p>

            {error && (
                <p className="error" role="alert">
                    {error}
                </p>
            )}

            {success && <p role="status">{success}</p>}

            <h3>
                {editingJobId !== null
                    ? "Edit Work Order"
                    : "Create Work Order"}
            </h3>

            <form className="job-form" onSubmit={saveJob}>
                <label>
                    Customer
                    <select
                        value={customerId}
                        onChange={(e) => {
                            setCustomerId(e.target.value);
                            setLocationId("");
                        }}
                        required
                    >
                        <option value="">Select customer</option>

                        {customers.map((customer) => (
                            <option key={customer.id} value={customer.id}>
                                {customer.name}
                            </option>
                        ))}
                    </select>
                </label>

                <label>
                    Service Location
                    <select
                        value={locationId}
                        onChange={(e) => setLocationId(e.target.value)}
                        disabled={!customerId}
                        required
                    >
                        <option value="">Select service location</option>

                        {availableLocations.map((location) => (
                            <option key={location.id} value={location.id}>
                                {location.address}
                            </option>
                        ))}
                    </select>
                </label>

                {customerId && availableLocations.length === 0 && (
                    <p className="full-width">
                        This customer has no service locations.
                        Add one in Customer Management first.
                    </p>
                )}

                <label>
                    Job Type
                    <input
                        placeholder="e.g. Plumbing, HVAC, Electrical"
                        value={jobType}
                        onChange={(e) => setJobType(e.target.value)}
                        required
                    />
                </label>

                <label>
                    Priority
                    <select
                        value={priority}
                        onChange={(e) => setPriority(e.target.value)}
                    >
                        <option value="low">Low</option>
                        <option value="normal">Normal</option>
                        <option value="high">High</option>
                        <option value="urgent">Urgent</option>
                    </select>
                </label>

                <label className="full-width">
                    Description
                    <textarea
                        placeholder="Describe the service issue..."
                        value={description}
                        onChange={(e) => setDescription(e.target.value)}
                        rows={3}
                        required
                    />
                </label>

                <button
                    type="submit"
                    disabled={
                        saving ||
                        !customerId ||
                        !locationId ||
                        !jobType.trim() ||
                        !description.trim()
                    }
                >
                    {saving
                        ? "Saving..."
                        : editingJobId !== null
                            ? "Save Changes"
                            : "Create Work Order"}
                </button>

                {editingJobId !== null && (
                    <button
                        type="button"
                        className="secondary-button"
                        onClick={cancelEditing}
                        disabled={saving}
                    >
                        Cancel
                    </button>
                )}
            </form>

            <h3>Existing Work Orders</h3>

            <input
                placeholder="Search work orders..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
            />

            <div className="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>Job ID</th>
                            <th>Customer</th>
                            <th>Job Type</th>
                            <th>Service Location</th>
                            <th>Priority</th>
                            <th>Status</th>
                            <th>Actions</th>
                        </tr>
                    </thead>

                    <tbody>
                        {filteredJobs.map((job) => (
                            <tr key={job.id}>
                                <td>#{job.id}</td>
                                <td>{job.customer_name}</td>
                                <td>{job.job_type}</td>
                                <td>{job.service_address}</td>
                                <td>{job.priority}</td>
                                <td>{job.status.replace(/_/g, " ")}</td>
                                <td>
                                    <div className="action-buttons">
                                        <button
                                            type="button"
                                            onClick={() => startEditing(job)}
                                        >
                                            Edit
                                        </button>

                                        <button
                                            type="button"
                                            className="delete-button"
                                            onClick={() => deleteJob(job)}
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

            {loading && <p>Loading work orders...</p>}

            {!loading && filteredJobs.length === 0 && !error && (
                <p>No work orders found.</p>
            )}
        </section>
    );
}
