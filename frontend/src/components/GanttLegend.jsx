import EmptyState from "./EmptyState";
import { formatMinutes, jobColor } from "../utils/format";

export default function GanttLegend({ jobs }) {
  if (!jobs || !jobs.length) {
    return <EmptyState message="No jobs to list yet." />;
  }
  return (
    <ul className="list-unstyled gantt-legend">
      {jobs.map((job) => (
        <li key={job.order_id} className="d-flex align-items-center gap-2">
          <svg width="14" height="14" aria-hidden="true">
            <rect width="14" height="14" fill={jobColor(job.order_id)} />
          </svg>
          <span>{job.order_id}</span>
          <span className={job.late_minutes > 0 ? "text-danger" : "text-success"}>
            {job.late_minutes > 0 ? `late ${formatMinutes(job.late_minutes)}` : "on time"}
          </span>
        </li>
      ))}
    </ul>
  );
}
