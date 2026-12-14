export default function ViolationsPanel({ violations }) {
  if (!violations || !violations.length) {
    return <p className="text-success">No violations</p>;
  }
  return (
    <div className="alert alert-danger" role="alert">
      <ul className="mb-0">
        {violations.map((item, index) => (
          <li key={`${item.code}-${index}`}>{item.code}: {item.message}</li>
        ))}
      </ul>
    </div>
  );
}
