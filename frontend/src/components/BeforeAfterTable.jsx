const ROWS = [
  ["Weighted tardiness", "weighted_tardiness", false],
  ["Late jobs", "late_jobs", false],
  ["Makespan", "makespan", false],
  ["Utilisation", "utilisation", true],
];

function changeWord(before, after, higherIsBetter) {
  if (before === undefined || after === undefined || before === after) {
    return "same";
  }
  return (higherIsBetter ? after > before : after < before) ? "better" : "worse";
}

export default function BeforeAfterTable({ before, after }) {
  return (
    <div className="panel">
      <div className="section-title mb-3">Before and after</div>
      <table className="table table-sm">
        <thead>
          <tr>
            <th scope="col">Metric</th>
            <th scope="col">Before</th>
            <th scope="col">After</th>
            <th scope="col">Change</th>
          </tr>
        </thead>
        <tbody>
          {ROWS.map(([label, key, higherIsBetter]) => (
            <tr key={key}>
              <td>{label}</td>
              <td>{before.metrics[key]}</td>
              <td>{after.metrics[key]}</td>
              <td>{changeWord(before.metrics[key], after.metrics[key], higherIsBetter)}</td>
            </tr>
          ))}
          <tr>
            <td>Violations</td>
            <td>{before.violations.length}</td>
            <td>{after.violations.length}</td>
            <td>{changeWord(before.violations.length, after.violations.length, false)}</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}
