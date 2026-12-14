import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import Gantt from "../components/Gantt";
import GanttLegend from "../components/GanttLegend";

const machines = [
  { machine_id: "CUT-1", machine_type: "cutting", speed: 1 },
  { machine_id: "MIL-1", machine_type: "milling", speed: 1 },
];
const ops = [
  { order_id: "ORD-00001", op_index: 0, op_type: "cutting", machine_id: "CUT-1",
    start_min: 0, end_min: 100 },
  { order_id: "ORD-00002", op_index: 0, op_type: "milling", machine_id: "MIL-1",
    start_min: 100, end_min: 200 },
];
const jobs = [
  { order_id: "ORD-00001", priority: "high", due_min: 100, end_min: 100, late_minutes: 0 },
  { order_id: "ORD-00002", priority: "urgent", due_min: 100, end_min: 200, late_minutes: 90 },
];
const downtimes = [{ id: 1, machine_id: "CUT-1", start_min: 300, end_min: 360,
  reason: "inspection" }];

function renderChart() {
  return render(
    <>
      <Gantt ops={ops} jobs={jobs} machines={machines} downtimes={downtimes}
        planStart="2026-03-02" />
      <GanttLegend jobs={jobs} />
    </>,
  );
}

describe("Gantt", () => {
  it("draws one bar per operation", () => {
    const { container } = renderChart();
    expect(container.querySelectorAll("rect.gantt-bar")).toHaveLength(2);
  });

  it("draws a hatch rectangle for downtime", () => {
    const { container } = renderChart();
    expect(container.querySelector("rect.gantt-downtime")).toHaveAttribute(
      "fill", "url(#hatch)");
  });

  it("describes late and on-time jobs in words", () => {
    renderChart();
    expect(screen.getByText("on time")).toBeInTheDocument();
    expect(screen.getByText(/late 1 h 30 min/)).toBeInTheDocument();
  });

  it("shows the empty state", () => {
    render(<Gantt ops={[]} jobs={[]} machines={machines} downtimes={[]}
      planStart="2026-03-02" />);
    expect(screen.getByText("No operations to draw yet.")).toBeInTheDocument();
  });
});
