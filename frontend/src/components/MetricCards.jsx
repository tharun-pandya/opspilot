const CARDS = [
  ["Weighted tardiness", "weighted_tardiness"],
  ["Late jobs", "late_jobs"],
  ["Makespan", "makespan"],
  ["Utilisation", "utilisation"],
];

export default function MetricCards({ metrics, solverStatus }) {
  if (!metrics) {
    return null;
  }
  return (
    <div className="row g-3 mb-3">
      {CARDS.map(([label, key]) => (
        <div className="col-6 col-lg-3" key={key}>
          <div className="card h-100 metric-card">
            <div className="card-body">
              <div className="text-muted small">{label}</div>
              <div className="fs-5">
                {key === "utilisation"
                  ? `${Math.round(metrics[key] * 100)}%`
                  : metrics[key]}
              </div>
            </div>
          </div>
        </div>
      ))}
      <div className="col-6 col-lg-3">
        <div className="card h-100">
          <div className="card-body">
            <div className="text-muted small">Solver status</div>
            <div className="fs-5">{solverStatus}</div>
          </div>
        </div>
      </div>
    </div>
  );
}
