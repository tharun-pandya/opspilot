export default function Loading({ text = "Loading..." }) {
  return (
    <div className="d-flex align-items-center gap-2" role="status">
      <span className="spinner-border spinner-border-sm" aria-hidden="true" />
      <span>{text}</span>
    </div>
  );
}
