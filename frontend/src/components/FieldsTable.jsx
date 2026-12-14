import ConfidenceCell from "./ConfidenceCell";
import EmptyState from "./EmptyState";

export default function FieldsTable({ fields, threshold }) {
  const entries = Object.entries(fields || {});
  if (!entries.length) {
    return <EmptyState message="No fields were extracted." />;
  }
  return (
    <table className="table table-sm">
      <thead>
        <tr>
          <th scope="col">Field</th>
          <th scope="col">Value</th>
          <th scope="col">Confidence</th>
        </tr>
      </thead>
      <tbody>
        {entries.map(([name, field]) => (
          <tr key={name}>
            <td>{name.replaceAll("_", " ")}</td>
            <td>{String(field.value ?? field.raw_text ?? "-")}</td>
            <td><ConfidenceCell value={field.confidence} threshold={threshold} /></td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
