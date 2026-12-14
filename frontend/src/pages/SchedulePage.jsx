import { useCallback, useState } from "react";
import {
  getLatestSchedule, listMachines, runSchedule,
} from "../api/client";
import EmptyState from "../components/EmptyState";
import ErrorAlert from "../components/ErrorAlert";
import Gantt from "../components/Gantt";
import GanttLegend from "../components/GanttLegend";
import JobsTable from "../components/JobsTable";
import MetricCards from "../components/MetricCards";
import ViolationsPanel from "../components/ViolationsPanel";
import { useAsync } from "../hooks/useAsync";

const STRATEGIES = ["cpsat", "edd", "fifo"];

export default function SchedulePage() {
  const [strategy, setStrategy] = useState("cpsat");
  const [timeLimit, setTimeLimit] = useState(10);
  const [running, setRunning] = useState(false);
  const [runError, setRunError] = useState(null);
  const loadLatest = useCallback(() => getLatestSchedule(), []);
  const loadMachines = useCallback(() => listMachines(), []);
  const latest = useAsync(loadLatest);
  const machinesState = useAsync(loadMachines);
  const plan = latest.data;

  const run = async () => {
    setRunning(true);
    setRunError(null);
    try {
      await runSchedule(strategy, timeLimit);
      latest.reload();
    } catch (failure) {
      setRunError(failure.message);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div>
      <header className="page-header mb-4">
        <h1 className="h3 mb-1">Schedule</h1>
        <p className="page-subtitle mb-0">
          Build a plan from accepted orders, check it, and read the result as a chart or table.
        </p>
      </header>
      <div className="row g-3 align-items-end mb-3">
        <div className="col-auto">
          <label className="form-label" htmlFor="strategy">Strategy</label>
          <select id="strategy" className="form-select" value={strategy}
            onChange={(event) => setStrategy(event.target.value)}>
            {STRATEGIES.map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </div>
        <div className="col-auto">
          <label className="form-label" htmlFor="time-limit">Time limit (seconds)</label>
          <input id="time-limit" type="number" min="1" max="60" className="form-control"
            value={timeLimit}
            onChange={(event) => setTimeLimit(Number(event.target.value))} />
        </div>
        <div className="col-auto">
          <button type="button" className="btn btn-primary" disabled={running} onClick={run}>
            {running && <span className="spinner-border spinner-border-sm me-2" aria-hidden="true" />}
            {running ? "Running" : "Run"}
          </button>
        </div>
      </div>
      {runError && <ErrorAlert message={runError} />}
      {latest.loading && !plan && <p className="text-muted">Loading the latest plan...</p>}
      {latest.error && !plan && <p className="text-muted">No plan loaded. Run one to see it.</p>}
      {!latest.loading && !plan && <EmptyState message="No schedule yet. Run one first." />}
      {plan && (
        <>
          <MetricCards metrics={plan.metrics} solverStatus={plan.solver_status} />
          {plan.used_fallback && <p><span className="badge text-bg-warning">Used EDD fallback</span></p>}
          <ViolationsPanel violations={plan.violations} />
          <div className="panel">
            <div className="section-title mb-3">Machine plan</div>
            <Gantt ops={plan.ops} jobs={plan.jobs}
              machines={machinesState.data || []} downtimes={plan.downtimes}
              planStart={plan.plan_start} />
            <GanttLegend jobs={plan.jobs} />
          </div>
          <div className="panel">
            <div className="section-title mb-3">Jobs</div>
            <JobsTable jobs={plan.jobs} planStart={plan.plan_start} />
          </div>
        </>
      )}
    </div>
  );
}
