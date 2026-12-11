import { useEffect, useState, type FormEvent } from "react";
import "./DispatchBoard.css";

const API_URL =
    import.meta.env.VITE_API_URL || "http://localhost:8000";

type Job = {
    id: number;
    customer_name: string;
    job_type: string;
    status: string;
};

type Technician = {
    id: number;
    name: string;
    active: boolean;
};

type JobSchedule = {
    id: number;
    job: number;
    technician: number;
    technician_name: string;
    start_at: string;
    end_at: string;
};

async function readError(response: Response): Promise<string> {
    const data: unknown = await response.json().catch(() => null);

    if (data && typeof data === "object") {
        const messages = Object.values(data)
            .flatMap((value) => (Array.isArray(value) ? value : [value]))
            .map(String);

        if (messages.length > 0) {
            return messages.join(" ");
        }
    }

    return `Request failed (HTTP ${response.status}).`;
}

function formatDate(value: string) {
    return new Date(value).toLocaleString(undefined, {
        dateStyle: "medium",
        timeStyle: "short",
    });
}

export default function DispatchBoard() {
    const [jobs, setJobs] = useState<Job[]>([]);
    const [technicians, setTechnicians] = useState<Technician[]>([]);
    const [schedules, setSchedules] = useState<JobSchedule[]>([]);
    const [editingScheduleId, setEditingScheduleId] = useState<number | null>(null);

    const [jobId, setJobId] = useState("");
    const [technicianId, setTechnicianId] = useState("");
    const [startAt, setStartAt] = useState("");
    const [endAt, setEndAt] = useState("");

    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");

    // Load work orders, technicians, and appointments
    async function loadData() {
        setLoading(true);

        try {
            const responses = await Promise.all([
                fetch(`${API_URL}/jobs/`),
                fetch(`${API_URL}/technicians/`),
                fetch(`${API_URL}/schedules/`),
            ]);

            for (const response of responses) {
                if (!response.ok) {
                    throw new Error(await readError(response));
                }
            }

            const [jobData, technicianData, scheduleData] =
                await Promise.all(responses.map((response) => response.json()));

            setJobs(jobData as Job[]);
            setTechnicians(technicianData as Technician[]);
            setSchedules(scheduleData as JobSchedule[]);
            setError("");
        } catch (err) {
            setError(
                err instanceof Error ? err.message : "Unable to load dispatch data."
            );
        } finally {
            setLoading(false);
        }
    }

    useEffect(() => {
        void loadData();
    }, []);

    // Offer unscheduled jobs, plus the current job while editing.
    const availableJobs = jobs.filter(
        (job) =>
            (job.status !== "completed" &&
                !schedules.some((schedule) => schedule.job === job.id)) ||
            schedules.some(
                (schedule) =>
                    schedule.id === editingScheduleId && schedule.job === job.id
            )
    );

    const activeTechnicians = technicians.filter(
        (technician) => technician.active
    );

    const sortedSchedules = [...schedules].sort(
        (a, b) =>
            new Date(a.start_at).getTime() -
            new Date(b.start_at).getTime()
    );

    function toLocalDateTime(value: string) {
        const date = new Date(value);

        const pad = (number: number) => String(number).padStart(2, "0");

        return (
            `${date.getFullYear()}-` +
            `${pad(date.getMonth() + 1)}-` +
            `${pad(date.getDate())}T` +
            `${pad(date.getHours())}:` +
            `${pad(date.getMinutes())}`
        );
    }

    function startEditing(schedule: JobSchedule) {
        setEditingScheduleId(schedule.id);
        setJobId(String(schedule.job));
        setTechnicianId(String(schedule.technician));
        setStartAt(toLocalDateTime(schedule.start_at));
        setEndAt(toLocalDateTime(schedule.end_at));
        setError("");
        setMessage("");
    }

    function cancelEditing() {
        setEditingScheduleId(null);
        setJobId("");
        setTechnicianId("");
        setStartAt("");
        setEndAt("");
    }

    // Create or update an appointment
    async function handleSchedule(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();

        setError("");
        setMessage("");

        if (!jobId || !technicianId || !startAt || !endAt) {
            setError("Please complete every field.");
            return;
        }

        const start = new Date(startAt);
        const end = new Date(endAt);

        if (
            Number.isNaN(start.getTime()) ||
            Number.isNaN(end.getTime()) ||
            end <= start
        ) {
            setError("End time must be after start time.");
            return;
        }

        setSaving(true);

        try {
            const isEditing = editingScheduleId !== null;
            const response = await fetch(
                isEditing
                    ? `${API_URL}/schedules/${editingScheduleId}/`
                    : `${API_URL}/schedules/`,
                {
                    method: isEditing ? "PATCH" : "POST",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        ...(isEditing ? {} : { job: Number(jobId) }),
                        technician: Number(technicianId),
                        start_at: start.toISOString(),
                        end_at: end.toISOString(),
                    }),
                }
            );

            if (!response.ok) {
                throw new Error(await readError(response));
            }

            // Refresh appointment data, then reset the form.
            await loadData();
            cancelEditing();
            setMessage(
                isEditing
                    ? "Appointment updated successfully."
                    : "Appointment scheduled successfully."
            );
        } catch (err) {
            setError(
                err instanceof Error ? err.message : "Unable to save appointment."
            );
        } finally {
            setSaving(false);
        }
    }

    // Cancel an existing appointment
    async function handleCancel(scheduleId: number) {
        if (!window.confirm("Cancel this appointment?")) {
            return;
        }

        setError("");
        setMessage("");

        try {
            const response = await fetch(
                `${API_URL}/schedules/${scheduleId}/`,
                { method: "DELETE" }
            );

            if (!response.ok) {
                throw new Error(await readError(response));
            }

            await loadData();
            setMessage("Appointment canceled successfully.");
        } catch (err) {
            setError(
                err instanceof Error ? err.message : "Unable to cancel appointment."
            );
        }
    }

    return (
        <section className="dispatch-board">
            <h2>Dispatch Board</h2>
            <p>Schedule work orders and manage technician assignments.</p>

            {error && <p className="dispatch-error">{error}</p>}
            {message && <p className="dispatch-success">{message}</p>}

            <div className="dispatch-panel">
                <h3>
                    {editingScheduleId !== null
                        ? "Edit Appointment"
                        : "Schedule a Work Order"}
                </h3>

                <form onSubmit={handleSchedule}>
                    <div className="dispatch-form-grid">
                        <label>
                            Work Order
                            <select
                                value={jobId}
                                onChange={(e) => setJobId(e.target.value)}
                                disabled={editingScheduleId !== null}
                                required
                            >
                                <option value="">Select a work order</option>

                                {availableJobs.map((job) => (
                                    <option key={job.id} value={job.id}>
                                        #{job.id} - {job.job_type} ({job.customer_name})
                                    </option>
                                ))}
                            </select>
                        </label>

                        <label>
                            Technician
                            <select
                                value={technicianId}
                                onChange={(e) => setTechnicianId(e.target.value)}
                                required
                            >
                                <option value="">Select a technician</option>

                                {activeTechnicians.map((technician) => (
                                    <option key={technician.id} value={technician.id}>
                                        {technician.name}
                                    </option>
                                ))}
                            </select>
                        </label>

                        <label>
                            Start Date & Time
                            <input
                                type="datetime-local"
                                value={startAt}
                                onChange={(e) => setStartAt(e.target.value)}
                                required
                            />
                        </label>

                        <label>
                            End Date & Time
                            <input
                                type="datetime-local"
                                value={endAt}
                                onChange={(e) => setEndAt(e.target.value)}
                                required
                            />
                        </label>
                    </div>

                    <button type="submit" disabled={saving || loading}>
                        {saving
                            ? "Saving..."
                            : editingScheduleId !== null
                                ? "Save Appointment Changes"
                                : "Schedule Job"}
                    </button>
                    {editingScheduleId !== null && (
                        <button
                            type="button"
                            className="dispatch-secondary"
                            onClick={cancelEditing}
                            disabled={saving}
                            style={{ marginLeft: 8 }}
                        >
                            Cancel Editing
                        </button>
                    )}
                </form>
            </div>

            <div className="dispatch-panel">
                <div className="dispatch-header">
                    <h3>Scheduled Appointments</h3>

                    <button
                        type="button"
                        className="dispatch-secondary"
                        onClick={() => void loadData()}
                        disabled={loading}
                    >
                        Refresh
                    </button>
                </div>

                {loading ? (
                    <p>Loading appointments...</p>
                ) : sortedSchedules.length === 0 ? (
                    <p>No appointments scheduled yet.</p>
                ) : (
                    <div className="dispatch-table-wrap">
                        <table>
                            <thead>
                                <tr>
                                    <th>Job</th>
                                    <th>Technician</th>
                                    <th>Start</th>
                                    <th>End</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>

                            <tbody>
                                {sortedSchedules.map((schedule) => {
                                    const job = jobs.find(
                                        (item) => item.id === schedule.job
                                    );

                                    return (
                                        <tr key={schedule.id}>
                                            <td>
                                                #{schedule.job} - {job?.job_type ?? "Work Order"}
                                            </td>

                                            <td>{schedule.technician_name}</td>

                                            <td>{formatDate(schedule.start_at)}</td>

                                            <td>{formatDate(schedule.end_at)}</td>

                                            <td>
                                                <button
                                                    type="button"
                                                    className="dispatch-secondary"
                                                    onClick={() => startEditing(schedule)}
                                                    disabled={saving}
                                                    style={{ marginRight: 8 }}
                                                >
                                                    Edit
                                                </button>
                                                <button
                                                    type="button"
                                                    className="dispatch-danger"
                                                    onClick={() => void handleCancel(schedule.id)}
                                                >
                                                    Cancel
                                                </button>
                                            </td>
                                        </tr>
                                    );
                                })}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </section>
    );
}
