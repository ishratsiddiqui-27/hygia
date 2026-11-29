import { getSettings, saveSettings } from "../lib/storage.js";

const $ = id => document.getElementById(id);
async function ping(url, path) {
  const response = await fetch(`${url.replace(/\/$/, "")}${path}`, { signal: AbortSignal.timeout(6000) });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}
function permissionOrigin(value) {
  const parsed = new URL(value);
  if (!["http:", "https:"].includes(parsed.protocol) || parsed.username || parsed.password) {
    throw new Error("Enter an HTTP or HTTPS service URL without credentials.");
  }
  return `${parsed.protocol}//${parsed.hostname}/*`;
}
async function requestConfiguredHosts(urls) {
  const origins = [...new Set(urls.map(permissionOrigin))];
  if (!await chrome.permissions.request({ origins })) {
    throw new Error("Chrome did not grant access to the configured service host.");
  }
}

const settings = await getSettings();
$("backend").value = settings.backendUrl;
$("nlp").value = settings.nlpUrl;
await chrome.storage.local.remove("mapsApiKey");

$("save").onclick = async () => {
  $("saved").textContent = "Requesting access to configured service hosts…";
  try {
    const backendUrl = $("backend").value.trim().replace(/\/$/, "");
    const nlpUrl = $("nlp").value.trim().replace(/\/$/, "");
    await requestConfiguredHosts([backendUrl, nlpUrl]);
    await saveSettings({ backendUrl, nlpUrl });
    $("saved").textContent = "Settings saved on this device.";
  } catch (error) { $("saved").textContent = error.message; }
};
$("test-backend").onclick = async () => {
  $("backend-status").textContent = "Checking…";
  try {
    const url = $("backend").value.trim();
    await requestConfiguredHosts([url]);
    const data = await ping(url, "/health");
    $("backend-status").textContent = `Connected · ${data.status}`;
  } catch (error) { $("backend-status").textContent = `Connection failed: ${error.message}`; }
};
$("test-nlp").onclick = async () => {
  $("nlp-status").textContent = "Checking…";
  try {
    const url = $("nlp").value.trim();
    await requestConfiguredHosts([url]);
    const data = await ping(url, "/health");
    $("nlp-status").textContent = `Connected · ${data.status}`;
  } catch (error) { $("nlp-status").textContent = `Connection failed: ${error.message}`; }
};
