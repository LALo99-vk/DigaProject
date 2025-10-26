const inDocker = window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1';
const API_BASE = inDocker ? `http://api:8000` : `http://localhost:8601`;

/**
 * Simple fetch wrapper
 */
async function call(path, opts = {}) {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok) {
    const txt = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${txt}`);
  }
  return res.json();
}

export const healthCheck = () => call("/health");
export const generateText = (body) =>
  call("/generate", { method: "POST", body: JSON.stringify(body) });
