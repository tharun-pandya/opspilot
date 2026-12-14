import { useCallback, useState } from "react";
import {
  addDowntime, deleteDowntime, getLatestSchedule, listDowntimes,
  listMachines, runSchedule,
} from "../api/client";
import BeforeAfterTable from "../components/BeforeAfterTable";
import DowntimesTable from "../components/DowntimesTable";
import ErrorAlert from "../components/ErrorAlert";
import Gantt from "../components/Gantt";
import { useAsync } from "../hooks/useAsync";

export default function DisruptionsPage() {
  const [machine, setMachine] = useState("");
  const [day, setDay] = useState(1);
  const [hour, setHour] = useState(0);
  const [duration, setDuration] = useState(60);
  const [reason, setReason] = useState("");
  const [before, setBefore] = useState(null);
  const [after, setAfter] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const loadDowntimes = useCallback(() => listDowntimes(), []);
  const loadMachines = useCallback(() => listMachines(), []);
  const windows = useAsync(loadDowntimes);
  const machineState = useAsync(loadMachines);

  const addAndReplan = async () => {
    setError(null);
    try {
      const current = await getLatestSchedule();
      setBefore(current);
      setBusy(true);
      const startMin = (day - 1) * 480 + hour * 60;
      await addDowntime(machine, startMin, startMin + Number(duration), reason);
      const updated = await runSchedule(current.strategy, 10);
      setAfter(updated);
      windows.reload();
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <header className="page-header mb-4">
        <h1 className="h3 mb-1">Disruptions</h1>
        <p className="page-subtitle mb-0">
          Add a machine breakdown, then compare the plan before and after re-planning.
        </p>
      </header>
      {error && <ErrorAlert message={error} />}
      <div className="panel">
        <div className="section-title mb-3">Current downtimes</div>
        <DowntimesTable rows={windows.data || []} loading={windows.loading}
          onRemove={(id) => deleteDowntime(id).then(windows.reload)} />
      </div>

      <div className="panel">
      <div className="section-title mb-3">Add a breakdown</div>
      <div className="row g-3">
        <div className="col-md-4">
          <label className="form-label" htmlFor="break-machine">Machine</label>
          <select id="break-machine" className="form-select" value={machine}
            onChange={(event) => setMachine(event.target.value)}>
            <option value="">Select...</option>
            {(machineState.data || []).map((item) => (
              <option key={item.machine_id} value={item.machine_id}>{item.machine_id}</option>
            ))}
          </select>
        </div>
        <div className="col-md-2">
          <label className="form-label" htmlFor="break-day">Start day</label>
          <input id="break-day" type="number" min="1" className="form-control"
            value={day} onChange={(event) => setDay(Number(event.target.value))} />
        </div>
        <div className="col-md-2">
          <label className="form-label" htmlFor="break-hour">Hour after 08:00</label>
          <input id="break-hour" type="number" min="0" max="7" className="form-control"
            value={hour} onChange={(event) => setHour(Number(event.target.value))} />
        </div>
        <div className="col-md-2">
          <label className="form-label" htmlFor="break-duration">Duration minutes</label>
          <input id="break-duration" type="number" min="1" className="form-control"
            value={duration} onChange={(event) => setDuration(Number(event.target.value))} />
        </div>
        <div className="col-md-4">
          <label className="form-label" htmlFor="break-reason">Reason</label>
          <input id="break-reason" className="form-control" value={reason}
            onChange={(event) => setReason(event.target.value)} />
        </div>
      </div>
      <button type="button" className="btn btn-primary mt-3" disabled={busy || !machine}
        onClick={addAndReplan}>
        {busy && <span className="spinner-border spinner-border-sm me-2" aria-hidden="true" />}
        Add breakdown and re-plan
      </button>
      <p className="text-muted mt-3">
        The re-plan builds a new plan for all jobs. Keeping already-started operations fixed
        is tested only in the evaluation stress test.
      </p>
      </div>

      {after && before && (
        <>
          <BeforeAfterTable before={before} after={after} />
          <div className="panel">
            <div className="section-title mb-3">New plan</div>
            <Gantt ops={after.ops} jobs={after.jobs}
              machines={machineState.data || []} downtimes={after.downtimes}
              planStart={after.plan_start} />
          </div>
        </>
      )}
    </div>
  );
}
