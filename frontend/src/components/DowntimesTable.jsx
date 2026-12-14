import EmptyState from "./EmptyState";
import Loading from "./Loading";

export default function DowntimesTable({ rows, loading, onRemove }) {
  if (loading) {
    return <Loading />;
  }
  if (!rows || !rows.length) {
    return <EmptyState message="No downtimes recorded." />;
  }
  return (
    <table className="table table-sm">
      <thead>
        <tr>
          <th scope="col">Machine</th>
          <th scope="col">Start</th>
          <th scope="col">End</th>
          <th scope="col">Reason</th>
          <th scope="col">Action</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((item) => (
          <tr key={item.id}>
            <td>{item.machine_id}</td>
            <td>{item.start_min}</td>
            <td>{item.end_min}</td>
            <td>{item.reason}</td>
            <td>
              <button type="button" className="btn btn-sm btn-outline-danger"
                onClick={() => onRemove(item.id)}>
                Remove
              </button>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
