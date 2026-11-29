export const defaults = { backendUrl: "http://127.0.0.1:8000", nlpUrl: "http://127.0.0.1:8001" };
export async function getSettings() { return { ...defaults, ...(await chrome.storage.local.get(defaults)) }; }
export async function saveSettings(settings) { await chrome.storage.local.set(settings); }
