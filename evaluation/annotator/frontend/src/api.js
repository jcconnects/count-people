// Calls to the local FastAPI backend (same origin in production, proxied by Vite in development).

async function request(path, options) {
  const response = await fetch(path, { cache: "no-store", ...options });
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const body = await response.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      // not JSON: keep the status line
    }
    throw new Error(detail);
  }
  return response.json();
}

export const fetchConfig = () => request("/api/config");
export const fetchRuns = () => request("/api/runs");
export const fetchLabels = (run, annotator) => request(`/api/runs/${run}/labels/${annotator}`);
export const saveLabels = (run, annotator, body) => request(`/api/runs/${run}/labels/${annotator}`, {
  method: "PUT",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});
export const imageUrl = (run, view) => `/images/${run}/${view}.jpg`;
