function apiBase() {
  return import.meta.env.VITE_API_URL || "http://localhost:8000";
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request(path, options = {}) {
  const url = apiBase() + path;
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new ApiError(`Cannot reach the API at ${url}. Is it running?`, 0);
  }
  const text = await response.text();
  let body = null;
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      body = text;
    }
  }
  if (!response.ok) {
    const detail = body && body.detail ? body.detail : `Request failed (${response.status})`;
    throw new ApiError(detail, response.status);
  }
  return body;
}

export function getHealth() {
  return request("/health");
}

export function getConfig() {
  return request("/config");
}

export function uploadDocument(file) {
  const form = new FormData();
  form.append("file", file);
  return request("/documents", { method: "POST", body: form });
}

export function listOrders(status) {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return request(`/orders${query}`);
}

export function getOrder(id) {
  return request(`/orders/${encodeURIComponent(id)}`);
}

export function updateOrder(id, fields) {
  return request(`/orders/${encodeURIComponent(id)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(fields),
  });
}

export function documentUrl(id) {
  return `${apiBase()}/orders/${encodeURIComponent(id)}/document`;
}

export function listMachines() {
  return request("/machines");
}

export function listDowntimes() {
  return request("/downtimes");
}

export function addDowntime(machineId, startMin, endMin, reason) {
  return request(`/machines/${encodeURIComponent(machineId)}/downtime`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ machine_id: machineId, start_min: startMin, end_min: endMin, reason }),
  });
}

export function deleteDowntime(id) {
  return request(`/downtimes/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export function runSchedule(strategy, timeLimitSeconds) {
  return request("/schedule/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ strategy, time_limit_seconds: timeLimitSeconds }),
  });
}

export function getLatestSchedule() {
  return request("/schedule/latest");
}

export function listRuns(limit) {
  return request(`/schedule/runs?limit=${limit}`);
}

export function explainOrder(id) {
  return request(`/explain/${encodeURIComponent(id)}`);
}

export function askQuestion(question) {
  return request("/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
}
