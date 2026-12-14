import EmptyState from "./EmptyState";
import { formatPlanMinute } from "../utils/format";

export default function JobsTable({ jobs, planStart }) {
  if (!jobs || !jobs.length) {
    return <EmptyState message="No jobs in this plan." />;
  }
  return (
    <table className="table table-sm">
      <thead>
        <tr>
          <th scope="col">Order</th>
          <th scope="col">Priority</th>
          <th scope="col">Due</th>
          <th scope="col">End</th>
          <th scope="col">Late minutes</th>
        </tr>
      </thead>
      <tbody>
        {jobs.map((job) => (
          <tr key={job.order_id} className={job.late_minutes > 0 ? "table-danger" : ""}>
            <td>{job.order_id}</td>
            <td>{job.priority}</td>
            <td>{formatPlanMinute(job.due_min, planStart)}</td>
            <td>{formatPlanMinute(job.end_min, planStart)}</td>
            <td>
              {job.late_minutes > 0 ? `Late ${job.late_minutes}` : "On time"}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
