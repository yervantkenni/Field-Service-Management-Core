import { useEffect, useState, type FormEvent } from "react";
import "./InvoiceManager.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

type Job = {
  id: number;
  customer_name: string;
  job_type: string;
  status: string;
};

type PriceListItem = {
  id: number;
  name: string;
  description: string;
  unit_price: string;
  active: boolean;
};

type InvoiceLineItem = {
  id: number;
  invoice: number;
  price_list_item: number | null;
  description: string;
  quantity: string;
  unit_price: string;
  line_total: string;
};

type Invoice = {
  id: number;
  job: number;
  status: "unpaid" | "paid";
  tax_rate: string;
  items: InvoiceLineItem[];
  subtotal: string;
  tax_amount: string;
  total_amount: string;
  created_at: string;
};

function describeError(value: unknown): string {
  if (typeof value === "string") return value;
  if (Array.isArray(value)) return value.map(describeError).join(" ");
  if (value && typeof value === "object") {
    return Object.entries(value)
      .map(([key, detail]) => `${key}: ${describeError(detail)}`)
      .join(" ");
  }
  return "The request could not be completed.";
}

async function apiRequest<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, options);
  const data: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    const reason = data ? describeError(data) : `HTTP ${response.status}`;
    throw new Error(reason);
  }

  return data as T;
}

function formatMoney(value: string): string {
  return Number(value).toLocaleString(undefined, {
    style: "currency",
    currency: "USD",
  });
}

export default function InvoiceManager() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [priceList, setPriceList] = useState<PriceListItem[]>([]);
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [selectedInvoiceId, setSelectedInvoiceId] = useState<number | null>(null);

  const [serviceName, setServiceName] = useState("");
  const [serviceDescription, setServiceDescription] = useState("");
  const [servicePrice, setServicePrice] = useState("");

  const [jobId, setJobId] = useState("");
  const [taxPercent, setTaxPercent] = useState("0");
  const [priceItemId, setPriceItemId] = useState("");
  const [quantity, setQuantity] = useState("1");

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loadData(focusInvoiceId?: number) {
    const [jobData, priceData, invoiceData] = await Promise.all([
      apiRequest<Job[]>("/jobs/"),
      apiRequest<PriceListItem[]>("/price-list/"),
      apiRequest<Invoice[]>("/invoices/"),
    ]);

    setJobs(jobData);
    setPriceList(priceData);
    setInvoices(invoiceData);
    setSelectedInvoiceId((previous) => {
      const candidate = focusInvoiceId ?? previous;
      return candidate !== null && invoiceData.some((item) => item.id === candidate)
        ? candidate
        : (invoiceData[0]?.id ?? null);
    });
  }

  async function refresh() {
    setLoading(true);
    setError("");
    try {
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load invoices.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  const eligibleJobs = jobs.filter(
    (job) =>
      job.status === "completed" &&
      !invoices.some((invoice) => invoice.job === job.id)
  );
  const activeServices = priceList.filter((item) => item.active);
  const selectedInvoice = invoices.find((item) => item.id === selectedInvoiceId);
  const selectedJob = jobs.find((job) => job.id === selectedInvoice?.job);

  async function createService(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const amount = Number(servicePrice);
    if (!serviceName.trim() || !Number.isFinite(amount) || amount < 0) {
      setError("Enter a service name and a nonnegative price.");
      return;
    }

    setBusy(true);
    setError("");
    setMessage("");
    try {
      await apiRequest<PriceListItem>("/price-list/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: serviceName.trim(),
          description: serviceDescription.trim(),
          unit_price: amount.toFixed(2),
          active: true,
        }),
      });
      await loadData();
      setServiceName("");
      setServiceDescription("");
      setServicePrice("");
      setMessage("Price-list service added.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to add service.");
    } finally {
      setBusy(false);
    }
  }

  async function createInvoice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const percent = Number(taxPercent);
    if (!jobId || !Number.isFinite(percent) || percent < 0 || percent > 100) {
      setError("Choose a completed job and a tax rate between 0% and 100%.");
      return;
    }

    setBusy(true);
    setError("");
    setMessage("");
    try {
      const created = await apiRequest<Invoice>("/invoices/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          job: Number(jobId),
          tax_rate: (percent / 100).toFixed(4),
        }),
      });
      await loadData(created.id);
      setJobId("");
      setTaxPercent("0");
      setMessage(`Invoice #${created.id} created. Add a service below.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create invoice.");
    } finally {
      setBusy(false);
    }
  }

  async function addLineItem(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const amount = Number(quantity);
    if (!selectedInvoice || !priceItemId || !Number.isFinite(amount) || amount <= 0) {
      setError("Select a service and enter a quantity greater than zero.");
      return;
    }

    setBusy(true);
    setError("");
    setMessage("");
    try {
      await apiRequest<InvoiceLineItem>(
        `/invoices/${selectedInvoice.id}/items/`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            price_list_item: Number(priceItemId),
            quantity: amount.toFixed(2),
          }),
        }
      );
      await loadData(selectedInvoice.id);
      setPriceItemId("");
      setQuantity("1");
      setMessage("Invoice charge added.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to add charge.");
    } finally {
      setBusy(false);
    }
  }

  async function markPaid() {
    if (!selectedInvoice || selectedInvoice.status === "paid") return;
    if (!window.confirm(`Mark Invoice #${selectedInvoice.id} as paid?`)) return;

    setBusy(true);
    setError("");
    setMessage("");
    try {
      await apiRequest<Invoice>(`/invoices/${selectedInvoice.id}/`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: "paid" }),
      });
      await loadData(selectedInvoice.id);
      setMessage(`Invoice #${selectedInvoice.id} marked paid.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update invoice.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="invoice-manager">
      <div className="invoice-header">
        <div>
          <h2>Invoice Manager</h2>
          <p>Create invoices for completed jobs and track payments.</p>
        </div>
        <button type="button" className="invoice-secondary" disabled={loading || busy} onClick={() => void refresh()}>
          Refresh
        </button>
      </div>

      {error && <p className="invoice-error" role="alert">{error}</p>}
      {message && <p className="invoice-success" role="status">{message}</p>}
      {loading && <p>Loading invoices...</p>}

      <div className="invoice-columns">
        <div className="invoice-panel">
          <h3>Add a Price-List Service</h3>
          <form onSubmit={createService} className="invoice-form">
            <label>Service name
              <input required value={serviceName} onChange={(e) => setServiceName(e.target.value)} placeholder="Water heater repair" />
            </label>
            <label>Description (optional)
              <input value={serviceDescription} onChange={(e) => setServiceDescription(e.target.value)} placeholder="Labor and diagnostic service" />
            </label>
            <label>Unit price ($)
              <input type="number" min="0" step="0.01" required value={servicePrice} onChange={(e) => setServicePrice(e.target.value)} placeholder="85.00" />
            </label>
            <button type="submit" disabled={busy || loading}>Add Service</button>
          </form>
          <div className="invoice-service-list">
            {priceList.map((item) => (
              <div key={item.id} className="invoice-service-row">
                <span>{item.name}{!item.active ? " (Inactive)" : ""}</span>
                <strong>{formatMoney(item.unit_price)}</strong>
              </div>
            ))}
            {!loading && priceList.length === 0 && <p>No services added yet.</p>}
          </div>
        </div>

        <div className="invoice-panel">
          <h3>Create an Invoice</h3>
          <form onSubmit={createInvoice} className="invoice-form">
            <label>Completed work order
              <select required value={jobId} onChange={(e) => setJobId(e.target.value)}>
                <option value="">Select a completed job</option>
                {eligibleJobs.map((job) => (
                  <option key={job.id} value={job.id}>
                    #{job.id} - {job.job_type} ({job.customer_name})
                  </option>
                ))}
              </select>
            </label>
            <label>Applicable tax rate (%)
              <input type="number" min="0" max="100" step="0.01" required value={taxPercent} onChange={(e) => setTaxPercent(e.target.value)} />
            </label>
            <p className="invoice-hint">Use 0% when no tax applies. Confirm the applicable rate before invoicing.</p>
            <button type="submit" disabled={busy || loading || eligibleJobs.length === 0}>Create Invoice</button>
          </form>
          {!loading && eligibleJobs.length === 0 && (
            <p className="invoice-hint">No uninvoiced completed jobs. Finish a job in Technician View to create another invoice.</p>
          )}
        </div>
      </div>

      <div className="invoice-panel">
        <h3>Existing Invoices</h3>
        {invoices.length === 0 ? (
          <p>No invoices yet.</p>
        ) : (
          <div className="invoice-selection">
            {invoices.map((invoice) => (
              <button
                key={invoice.id}
                type="button"
                className={invoice.id === selectedInvoiceId ? "invoice-select is-selected" : "invoice-select"}
                onClick={() => {
                  setSelectedInvoiceId(invoice.id);
                  setPriceItemId("");
                  setQuantity("1");
                  setError("");
                  setMessage("");
                }}
              >
                <span>Invoice #{invoice.id} · Job #{invoice.job}</span>
                <strong>{formatMoney(invoice.total_amount)}</strong>
                <small>{invoice.status === "paid" ? "Paid" : "Unpaid"}</small>
              </button>
            ))}
          </div>
        )}
      </div>

      {selectedInvoice && (
        <div className="invoice-panel">
          <div className="invoice-detail-header">
            <div>
              <h3>Invoice #{selectedInvoice.id}</h3>
              <p>
                Job #{selectedInvoice.job}
                {selectedJob ? ` - ${selectedJob.job_type} (${selectedJob.customer_name})` : ""}
              </p>
            </div>
            <span className={selectedInvoice.status === "paid" ? "invoice-status is-paid" : "invoice-status"}>
              {selectedInvoice.status === "paid" ? "Paid" : "Unpaid"}
            </span>
          </div>

          <div className="invoice-table-wrap">
            <table className="invoice-table">
              <thead>
                <tr><th>Service</th><th>Qty.</th><th>Unit price</th><th>Line total</th></tr>
              </thead>
              <tbody>
                {selectedInvoice.items.map((item) => (
                  <tr key={item.id}>
                    <td>{item.description}</td>
                    <td>{item.quantity}</td>
                    <td>{formatMoney(item.unit_price)}</td>
                    <td>{formatMoney(item.line_total)}</td>
                  </tr>
                ))}
                {selectedInvoice.items.length === 0 && (
                  <tr><td colSpan={4}>No charges yet. Add one below.</td></tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="invoice-totals">
            <div><span>Subtotal</span><strong>{formatMoney(selectedInvoice.subtotal)}</strong></div>
            <div><span>Tax ({(Number(selectedInvoice.tax_rate) * 100).toFixed(2)}%)</span><strong>{formatMoney(selectedInvoice.tax_amount)}</strong></div>
            <div className="invoice-grand-total"><span>Total</span><strong>{formatMoney(selectedInvoice.total_amount)}</strong></div>
          </div>

          {selectedInvoice.status === "unpaid" && (
            <>
              <h4>Add a Charge</h4>
              <form onSubmit={addLineItem} className="invoice-item-form">
                <label>Service
                  <select value={priceItemId} required onChange={(e) => setPriceItemId(e.target.value)}>
                    <option value="">Select a service</option>
                    {activeServices.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.name} — {formatMoney(item.unit_price)}
                      </option>
                    ))}
                  </select>
                </label>
                <label>Quantity
                  <input type="number" min="0.01" step="0.01" required value={quantity} onChange={(e) => setQuantity(e.target.value)} />
                </label>
                <button type="submit" disabled={busy || loading || activeServices.length === 0}>Add Charge</button>
              </form>
              <button type="button" className="invoice-paid-button" disabled={busy || loading || selectedInvoice.items.length === 0} onClick={() => void markPaid()}>
                Mark Invoice Paid
              </button>
            </>
          )}
          {selectedInvoice.status === "paid" && (
            <p className="invoice-hint">This invoice is paid and locked against further changes.</p>
          )}
        </div>
      )}
      <p className="invoice-hint">Payment status is tracked in this demo. No credit card or bank payment is processed.</p>
    </section>
  );
}
