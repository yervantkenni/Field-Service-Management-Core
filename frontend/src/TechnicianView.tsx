import { useEffect, useState } from "react";
import "./TechnicianView.css";

const API_URL =
  import.meta.env.VITE_API_URL || "http://localhost:8000";

type JobStatus = "new" | "scheduled" | "in_progress" | "completed";

type Technician = {
  id: number;
  name: string;
  active: boolean;
};

type Job = {
  id: number;
  customer_name: string;
  service_address: string;
  job_type: string;
  description: string;
  priority: string;
  status: JobStatus;
  technician_notes: string;
};

type JobSchedule = {
  id: number;
  job: number;
  technician: number;
  start_at: string;
  end_at: string;
};

function formatDate(value: string) {
  return new Date(value).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default function TechnicianView() {
  const [technicians, setTechnicians] = useState<Technician[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [schedules, setSchedules] = useState<JobSchedule[]>([]);

  const [selectedTechnicianId, setSelectedTechnicianId] = useState("");
  const [notes, setNotes] = useState<Record<number, string>>({});

  const [loading, setLoading] = useState(true);
  const [savingJobId, setSavingJobId] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const responses = await Promise.all([
        fetch(`${API_URL}/technicians/`),
        fetch(`${API_URL}/jobs/`),
        fetch(`${API_URL}/schedules/`),
      ]);

      if (responses.some((response) => !response.ok)) {
        throw new Error("Unable to load technician information.");
      }

      const [technicianData, jobData, scheduleData] =
        await Promise.all(responses.map((response) => response.json()));

      const technicianList = technicianData as Technician[];
      const jobList = jobData as Job[];

      setTechnicians(technicianList);
      setJobs(jobList);
      setSchedules(scheduleData as JobSchedule[]);

      setNotes(
        Object.fromEntries(
          jobList.map((job) => [job.id, job.technician_notes || ""])
        )
      );

      setSelectedTechnicianId((current) => {
        if (technicianList.some((tech) => String(tech.id) === current)) {
          return current;
        }
        return String(technicianList[0]?.id ?? "");
      });
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load data."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadData();
  }, []);

  const assignedJobs = schedules
    .filter(
      (schedule) =>
        schedule.technician === Number(selectedTechnicianId)
    )
    .flatMap((schedule) => {
      const job = jobs.find((item) => item.id === schedule.job);
      return job ? [{ schedule, job }] : [];
    })
    .sort(
      (a, b) =>
        new Date(a.schedule.start_at).getTime() -
        new Date(b.schedule.start_at).getTime()
    );

  async function saveJob(job: Job, nextStatus?: JobStatus) {
    setError("");
    setMessage("");
    setSavingJobId(job.id);

    try {
      const response = await fetch(`${API_URL}/jobs/${job.id}/`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          technician_notes: notes[job.id] ?? "",
          ...(nextStatus ? { status: nextStatus } : {}),
        }),
      });

      if (!response.ok) {
        throw new Error(`Unable to update job (HTTP ${response.status}).`);
      }

      const updatedJob = (await response.json()) as Job;

      setJobs((current) =>
        current.map((item) =>
          item.id === updatedJob.id ? updatedJob : item
        )
      );

      setNotes((current) => ({
        ...current,
        [job.id]: updatedJob.technician_notes || "",
      }));

      setMessage(
        nextStatus
          ? `Job #${job.id} updated to ${nextStatus.replace("_", " ")}.`
          : `Notes saved for Job #${job.id}.`
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to update job."
      );
    } finally {
      setSavingJobId(null);
    }
  }

  return (
    <section className="technician-view">
      <h2>Technician View</h2>
      <p>View assigned work orders, update statuses, and save notes.</p>

      <div className="technician-toolbar">
        <label>
          Select Technician
          <select
            value={selectedTechnicianId}
            onChange={(event) => {
              setSelectedTechnicianId(event.target.value);
              setMessage("");
              setError("");
            }}
          >
            {technicians.length === 0 && (
              <option value="">No technicians available</option>
            )}

            {technicians.map((technician) => (
              <option key={technician.id} value={technician.id}>
                {technician.name}
                {!technician.active ? " (Inactive)" : ""}
              </option>
            ))}
          </select>
        </label>

        <button
          type="button"
          onClick={() => void loadData()}
          disabled={loading}
        >
          Refresh Jobs
        </button>
      </div>

      {error && <p className="technician-error">{error}</p>}
      {message && <p className="technician-success">{message}</p>}

      {loading ? (
        <p>Loading technician jobs...</p>
      ) : assignedJobs.length === 0 ? (
        <p>No work orders are assigned to this technician.</p>
      ) : (
        <div className="technician-job-list">
          {assignedJobs.map(({ job, schedule }) => (
            <article key={schedule.id} className="technician-job-card">
              <div className="technician-job-heading">
                <h3>
                  Job #{job.id} — {job.job_type}
                </h3>
                <span className="technician-status">
                  {job.status.replace("_", " ")}
                </span>
              </div>

              <p><strong>Customer:</strong> {job.customer_name}</p>
              <p><strong>Location:</strong> {job.service_address}</p>
              <p><strong>Description:</strong> {job.description}</p>
              <p><strong>Priority:</strong> {job.priority}</p>
              <p>
                <strong>Appointment:</strong>{" "}
                {formatDate(schedule.start_at)} –{" "}
                {formatDate(schedule.end_at)}
              </p>

              <label className="technician-notes-label">
                Technician Notes
                <textarea
                  rows={4}
                  placeholder="Describe the work performed..."
                  value={notes[job.id] ?? ""}
                  onChange={(event) =>
                    setNotes((current) => ({
                      ...current,
                      [job.id]: event.target.value,
                    }))
                  }
                  disabled={savingJobId === job.id}
                />
              </label>

              <div className="technician-actions">
                <button
                  type="button"
                  disabled={savingJobId !== null}
                  onClick={() => void saveJob(job)}
                >
                  Save Notes
                </button>

                {job.status === "scheduled" && (
                  <button
                    type="button"
                    disabled={savingJobId !== null}
                    onClick={() => void saveJob(job, "in_progress")}
                  >
                    Start Job
                  </button>
                )}

                {job.status === "in_progress" && (
                  <button
                    type="button"
                    disabled={savingJobId !== null}
                    onClick={() => void saveJob(job, "completed")}
                  >
                    Mark Completed
                  </button>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
