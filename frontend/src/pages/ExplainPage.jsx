import { useCallback, useState } from "react";
import { askQuestion, getLatestSchedule, explainOrder } from "../api/client";
import EmptyState from "../components/EmptyState";
import ErrorAlert from "../components/ErrorAlert";
import Loading from "../components/Loading";
import { useAsync } from "../hooks/useAsync";

const EXAMPLES = [
  "What happens when a machine misses two oil checks?",
  "How are urgent orders prioritised?",
  "When must a machine have a tool change?",
];

export default function ExplainPage() {
  const load = useCallback(() => getLatestSchedule(), []);
  const { data, loading, error } = useAsync(load);
  const [selected, setSelected] = useState("");
  const [explanation, setExplanation] = useState(null);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState(null);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState(null);

  const jobs = [...(data?.jobs || [])].sort((first, second) =>
    second.late_minutes - first.late_minutes);

  const show = async (orderId) => {
    setSelected(orderId);
    setExplanation(null);
    setFailure(null);
    try {
      setExplanation(await explainOrder(orderId));
    } catch (problem) {
      setFailure(problem.message);
    }
  };

  const ask = async (text) => {
    setBusy(true);
    setFailure(null);
    try {
      setAnswer(await askQuestion(text));
    } catch (problem) {
      setFailure(problem.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <header className="page-header mb-4">
        <h1 className="h3 mb-1">Explain and ask</h1>
        <p className="page-subtitle mb-0">
          See why a job waited, and search the factory knowledge notes.
        </p>
      </header>
      <div className="row g-4">
        <div className="col-lg-6">
          <div className="card h-100">
            <div className="card-body">
              <h2 className="h5">Why a job was late</h2>
              {loading && <Loading />}
              {error && <ErrorAlert message={error.message} />}
              {!loading && !jobs.length && <EmptyState message="Run a schedule first." />}
              {jobs.length > 0 && (
                <>
                  <label className="form-label" htmlFor="explain-job">Job</label>
                  <select id="explain-job" className="form-select mb-3" value={selected}
                    onChange={(event) => show(event.target.value)}>
                    <option value="">Select a job...</option>
                    {jobs.map((job) => (
                      <option key={job.order_id} value={job.order_id}>
                        {job.order_id} ({job.late_minutes} late)
                      </option>
                    ))}
                  </select>
                </>
              )}
              {failure && <ErrorAlert message={failure} />}
              {explanation && (
                <>
                  <pre className="text-wrap">{explanation.text}</pre>
                  <table className="table table-sm">
                    <thead>
                      <tr>
                        <th scope="col">Op</th><th scope="col">Machine</th>
                        <th scope="col">Start</th><th scope="col">Blocking job</th>
                      </tr>
                    </thead>
                    <tbody>
                      {explanation.steps.map((step) => (
                        <tr key={step.op_index}>
                          <td>{step.op_type}</td><td>{step.machine_id}</td>
                          <td>{step.start_min}</td>
                          <td>{step.blocking_job || "none"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </>
              )}
            </div>
          </div>
        </div>
        <div className="col-lg-6">
          <div className="card h-100">
            <div className="card-body">
              <h2 className="h5">Ask the knowledge base</h2>
              <label className="form-label" htmlFor="ask-question">Question</label>
              <textarea id="ask-question" className="form-control" rows="3"
                value={question} onChange={(event) => setQuestion(event.target.value)} />
              <button type="button" className="btn btn-primary mt-2"
                disabled={busy || !question} onClick={() => ask(question)}>
                {busy && <span className="spinner-border spinner-border-sm me-2" aria-hidden="true" />}
                Ask
              </button>
              <div className="d-flex flex-wrap gap-2 mt-3">
                {EXAMPLES.map((example) => (
                  <button type="button" key={example}
                    className="btn btn-sm btn-outline-secondary" onClick={() => {
                      setQuestion(example);
                      ask(example);
                    }}>
                    {example}
                  </button>
                ))}
              </div>
              {answer && (
                <div className="mt-3">
                  <p>{answer.answer}</p>
                  <p><span className="badge text-bg-info">
                    LLM used: {answer.used_llm ? "yes" : "no"}
                  </span></p>
                  <ul>
                    {answer.passages.map((passage, index) => (
                      <li key={`${passage.file}-${index}`}>
                        {passage.file} ({passage.score})
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        </div>
    </div>
    </div>
  );
}
