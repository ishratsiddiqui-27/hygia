import { getSettings } from "./storage.js";

async function request(url, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);
  try {
    const response = await fetch(url, { ...options, signal: controller.signal, headers: { "Content-Type": "application/json", ...(options.headers || {}) } });
    if (!response.ok) throw new Error(`Request failed (${response.status})`);
    return response.status === 204 ? null : response.json();
  } finally { clearTimeout(timer); }
}
export async function backend(path, options) { const { backendUrl } = await getSettings(); return request(`${backendUrl.replace(/\/$/, "")}${path}`, options); }
export async function nlpClassify(text) { const { nlpUrl } = await getSettings(); return request(`${nlpUrl.replace(/\/$/, "")}/ml/classify`, { method: "POST", body: JSON.stringify({ complaint_text: text }) }); }
