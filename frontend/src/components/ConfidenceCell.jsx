export default function ConfidenceCell({ value, threshold }) {
  const number = Math.round(Number(value) || 0);
  const width = number >= 90 ? "w-100" : number >= 70 ? "w-75"
    : number >= 40 ? "w-50" : "w-25";
  return (
    <div className="confidence-cell">
      <span>{number}</span>
      <div
        className="progress mt-1"
        role="progressbar"
        aria-label="Field confidence"
        aria-valuenow={number}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div className={`progress-bar ${width}`} />
      </div>
      {number < threshold && <span className="text-warning-emphasis">Low</span>}
    </div>
  );
}
