import EmptyState from "./EmptyState";
import { formatPlanMinute, jobColor } from "../utils/format";

const SCALE = 0.6;
const LABEL_WIDTH = 80;
const ROW_HEIGHT = 34;

export default function Gantt({ ops, jobs, machines, downtimes, planStart }) {
  if (!ops || !ops.length) {
    return <EmptyState message="No operations to draw yet." />;
  }
  const machineRows = machines || [];
  const windows = downtimes || [];
  const lastMinute = Math.max(
    ...ops.map((item) => item.end_min),
    ...windows.map((item) => item.end_min),
    480,
  );
  const width = LABEL_WIDTH + lastMinute * SCALE + 20;
  const height = machineRows.length * ROW_HEIGHT + 26;
  const late = new Set((jobs || []).filter((job) => job.late_minutes > 0)
    .map((job) => job.order_id));
  const ticks = [];
  for (let minute = 0; minute <= lastMinute; minute += 480) {
    ticks.push(minute);
  }

  return (
    <div
      className="gantt-wrap"
      tabIndex={0}
      role="img"
      aria-label={`Gantt with ${ops.length} operations on ${machineRows.length} machines and ${late.size} late jobs.`}
    >
      <svg width={width} height={height}>
        <defs>
          <pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse"
            patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="8" stroke="var(--downtime)" strokeWidth="3" />
          </pattern>
        </defs>
        {ticks.map((minute) => (
          <g key={minute} className="gantt-axis">
            <line x1={LABEL_WIDTH + minute * SCALE} y1={0}
              x2={LABEL_WIDTH + minute * SCALE} y2={height - 24} />
            <text x={LABEL_WIDTH + minute * SCALE + 3} y={height - 8}>Day {minute / 480 + 1}</text>
          </g>
        ))}
        {machineRows.map((machine, row) => (
          <text key={machine.machine_id} x={4} y={row * ROW_HEIGHT + 22}>{machine.machine_id}</text>
        ))}
        {windows.map((item, index) => {
          const row = machineRows.findIndex((machine) => machine.machine_id === item.machine_id);
          if (row < 0) return null;
          return (
            <rect key={index} className="gantt-downtime"
              x={LABEL_WIDTH + item.start_min * SCALE} y={row * ROW_HEIGHT + 5}
              width={Math.max(1, (item.end_min - item.start_min) * SCALE)}
              height={ROW_HEIGHT - 10} fill="url(#hatch)">
              <title>{item.reason || "Downtime"}: {formatPlanMinute(item.start_min, planStart)}</title>
            </rect>
          );
        })}
        {ops.map((item, index) => {
          const row = machineRows.findIndex((machine) => machine.machine_id === item.machine_id);
          if (row < 0) return null;
          const barWidth = Math.max(1, (item.end_min - item.start_min) * SCALE);
          return (
            <g key={`${item.order_id}-${item.op_index}-${index}`}>
              <rect className={`gantt-bar ${late.has(item.order_id) ? "gantt-bar--late" : ""}`}
                x={LABEL_WIDTH + item.start_min * SCALE} y={row * ROW_HEIGHT + 5}
                width={barWidth} height={ROW_HEIGHT - 10}
                fill={jobColor(item.order_id)}
                stroke={late.has(item.order_id) ? "var(--late)" : "none"}>
                <title>{item.order_id}, operation {item.op_index} ({item.op_type}) on {item.machine_id}: {formatPlanMinute(item.start_min, planStart)} to {formatPlanMinute(item.end_min, planStart)}</title>
              </rect>
              {barWidth >= 42 && (
                <text x={LABEL_WIDTH + item.start_min * SCALE + 3} y={row * ROW_HEIGHT + 22}>
                  {item.order_id.slice(-5)}
                </text>
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
}
