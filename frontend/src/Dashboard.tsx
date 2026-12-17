import { useEffect, useState } from "react";
import "./Dashboard.css";

const API_URL =
  import.meta.env.VITE_API_URL || "http://localhost:8000";

type DashboardMetrics = {
  date: string;
  jobs_today: number;
  open_jobs: number;
  completed_jobs: number;
  weekly_revenue: string;
};

const currencyFormatter = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});

function formatBusinessDate(date: string): string {
  // Treat the API's YYYY-MM-DD as a local calendar date,
  // avoiding a timezone shift caused by parsing it as UTC.
  const parsed = new Date(`${date}T00:00:00`);
  return Number.isNaN(parsed.getTime())
    ? date
    : parsed.toLocaleDateString(undefined, {
        weekday: "long",
        month: "long",
        day: "numeric",
        year: "numeric",
      });
}

export default function Dashboard() {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadDashboard() {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_URL}/dashboard/`);

      if (!response.ok) {
        throw new Error(`Dashboard request failed (HTTP ${response.status}).`);
      }

      const data = (await response.json()) as DashboardMetrics;
      setMetrics(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load dashboard data."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadDashboard();
  }, []);

  const cards = metrics
    ? [
        {
          title: "Jobs Today",
          value: String(metrics.jobs_today),
          note: "Appointments starting today",
          accent: "blue",
        },
        {
          title: "Open Jobs",
          value: String(metrics.open_jobs),
          note: "Not yet completed",
          accent: "amber",
        },
        {
          title: "Completed Jobs",
          value: String(metrics.completed_jobs),
          note: "All-time completed work orders",
          accent: "green",
        },
        {
          title: "Weekly Revenue",
          value: currencyFormatter.format(Number(metrics.weekly_revenue)),
          note: "Payments recorded this week",
          accent: "violet",
        },
      ]
    : [];

  return (
    <section className="fsm-dashboard" aria-labelledby="dashboard-title">
      <header className="fsm-dashboard-header">
        <div>
          <p className="fsm-dashboard-eyebrow">BUSINESS OVERVIEW</p>
          <h2 id="dashboard-title">Dashboard</h2>
          <p className="fsm-dashboard-subtitle">
            {metrics
              ? formatBusinessDate(metrics.date)
              : "Your field service business at a glance"}
          </p>
        </div>
        <button
          type="button"
          className="fsm-dashboard-refresh"
          onClick={() => void loadDashboard()}
          disabled={loading}
        >
          {loading ? "Refreshing..." : "Refresh"}
        </button>
      </header>

      {error && (
        <p className="fsm-dashboard-error" role="alert">
          {error}
        </p>
      )}

      {loading && !metrics ? (
        <p className="fsm-dashboard-loading">Loading dashboard metrics...</p>
      ) : metrics ? (
        <div className="fsm-dashboard-grid">
          {cards.map((card) => (
            <article
              key={card.title}
              className={`fsm-dashboard-card fsm-dashboard-card--${card.accent}`}
            >
              <h3>{card.title}</h3>
              <p className="fsm-dashboard-value">{card.value}</p>
              <p className="fsm-dashboard-note">{card.note}</p>
            </article>
          ))}
        </div>
      ) : null}

      <p className="fsm-dashboard-footnote">
        Revenue reflects invoices marked paid during the current business week;
        it is not a bank settlement report. Select Refresh to see changes made
        elsewhere in the application.
      </p>
    </section>
  );
}
