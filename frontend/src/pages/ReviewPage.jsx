import { useCallback, useEffect, useState } from "react";
import { documentUrl, getOrder, listOrders, updateOrder } from "../api/client";
import EmptyState from "../components/EmptyState";
import ErrorAlert from "../components/ErrorAlert";
import Loading from "../components/Loading";
import { useAsync } from "../hooks/useAsync";
import { useConfig } from "../context/ConfigContext";

const EMPTY_FORM = {
  customer: "", family: "", quantity: "", issue_date: "", due_date: "", priority: "",
};

export default function ReviewPage() {
  const { config } = useConfig();
  const [selected, setSelected] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [result, setResult] = useState(null);
  const [saveError, setSaveError] = useState(null);
  const load = useCallback(() => listOrders("needs_review"), []);
  const { data, loading, error, reload } = useAsync(load);
  const orders = data || [];

  useEffect(() => {
    if (selected) {
      getOrder(selected).then(
        (order) => setForm({
          customer: order.customer || "", family: order.family || "",
          quantity: order.quantity || "", issue_date: order.issue_date || "",
          due_date: order.due_date || "", priority: order.priority || "",
        }),
        (failure) => setSaveError(failure.message),
      );
    }
  }, [selected]);

  const quantityValid = Number(form.quantity) > 0 && Number.isInteger(Number(form.quantity));
  const datesValid = !form.issue_date || !form.due_date || form.due_date >= form.issue_date;

  const save = async () => {
    if (!quantityValid || !datesValid) {
      return;
    }
    setSaveError(null);
    try {
      const response = await updateOrder(selected, {
        ...form, quantity: Number(form.quantity),
      });
      setResult(response.status === "accepted"
        ? "Accepted"
        : `Still needs review: ${response.issues.join("; ")}`);
      reload();
    } catch (failure) {
      setSaveError(failure.message);
    }
  };

  return (
    <div>
      <header className="page-header mb-4">
        <h1 className="h3 mb-1">Review orders</h1>
        <p className="page-subtitle mb-0">
          Correct the fields that OCR could not read confidently, then save the order.
        </p>
      </header>
      {loading && <Loading />}
      {error && <ErrorAlert message={error.message} onRetry={reload} />}
      <div className="review-layout">
        <div>
          {!loading && !orders.length && <EmptyState message="No orders need review." />}
          <div className="list-group">
            {orders.map((order) => (
              <button type="button" key={order.order_id}
                className={`list-group-item list-group-item-action ${selected === order.order_id ? "active" : ""}`}
                onClick={() => { setSelected(order.order_id); setResult(null); }}>
                {order.order_id} <span className="text-muted">({(order.issues || []).length} reasons)</span>
              </button>
            ))}
          </div>
        </div>
        <div>
          {!selected && <EmptyState message="Select an order to review it." />}
          {selected && (
            <div className="card">
              <div className="card-body">
                <img src={documentUrl(selected)} alt={`Work order ${selected}`} className="img-fluid mb-3" />
                <div className="alert alert-warning" role="alert">
                  {(orders.find((order) => order.order_id === selected)?.issues || []).join("; ")}
                </div>
                <div className="mb-3">
                  <label className="form-label" htmlFor="review-customer">Customer</label>
                  <input id="review-customer" className="form-control" value={form.customer}
                    onChange={(event) => setForm({ ...form, customer: event.target.value })} />
                </div>
                <div className="mb-3">
                  <label className="form-label" htmlFor="review-family">Product family</label>
                  <select id="review-family" className="form-select" value={form.family}
                    onChange={(event) => setForm({ ...form, family: event.target.value })}>
                    <option value="">Select...</option>
                    {(config?.families || []).map((family) => (
                      <option key={family} value={family}>{family}</option>
                    ))}
                  </select>
                </div>
                <div className="mb-3">
                  <label className="form-label" htmlFor="review-quantity">Quantity</label>
                  <input id="review-quantity" type="number"
                    className={`form-control ${quantityValid ? "" : "is-invalid"}`}
                    value={form.quantity}
                    onChange={(event) => setForm({ ...form, quantity: event.target.value })} />
                  <div className="invalid-feedback">Enter a positive whole number.</div>
                </div>
                <div className="mb-3">
                  <label className="form-label" htmlFor="review-issue">Issue date</label>
                  <input id="review-issue" type="date" className="form-control"
                    value={form.issue_date}
                    onChange={(event) => setForm({ ...form, issue_date: event.target.value })} />
                </div>
                <div className="mb-3">
                  <label className="form-label" htmlFor="review-due">Due date</label>
                  <input id="review-due" type="date" className={`form-control ${datesValid ? "" : "is-invalid"}`}
                    value={form.due_date}
                    onChange={(event) => setForm({ ...form, due_date: event.target.value })} />
                  <div className="invalid-feedback">Due date cannot be before issue date.</div>
                </div>
                <div className="mb-3">
                  <label className="form-label" htmlFor="review-priority">Priority</label>
                  <select id="review-priority" className="form-select" value={form.priority}
                    onChange={(event) => setForm({ ...form, priority: event.target.value })}>
                    <option value="">Select...</option>
                    {(config?.priorities || []).map((priority) => (
                      <option key={priority} value={priority}>{priority}</option>
                    ))}
                  </select>
                </div>
                <button type="button" className="btn btn-primary" onClick={save}>Save</button>
                {result && <p className="mt-3">{result}</p>}
                {saveError && <ErrorAlert message={saveError} />}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
