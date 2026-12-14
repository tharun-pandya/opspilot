const STYLES = {
  Accepted: "text-bg-success",
  "Needs review": "text-bg-warning",
  Duplicate: "text-bg-secondary",
  Error: "text-bg-danger",
};

export default function StatusBadge({ status }) {
  const text = {
    accepted: "Accepted",
    needs_review: "Needs review",
    duplicate: "Duplicate",
    error: "Error",
  }[status] || status;
  return <span className={`badge ${STYLES[text] || "text-bg-secondary"}`}>{text}</span>;
}
