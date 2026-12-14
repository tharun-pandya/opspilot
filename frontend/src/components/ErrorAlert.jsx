export default function ErrorAlert({ message, onRetry }) {
  return (
    <div className="alert alert-danger" role="alert">
      <span>{message}</span>
      {onRetry && (
        <button type="button" className="btn btn-sm btn-outline-danger ms-3" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}
