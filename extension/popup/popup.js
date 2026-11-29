import { backend, nlpClassify } from "../lib/api_client.js";

const $ = (id) => document.getElementById(id);
const HYDERABAD = { lat: 17.385, lng: 78.4867 };
const dashboardMode = new URLSearchParams(location.search).get("view") === "map";
let restaurants = [];
let restaurantDataLoaded = false;
let selected = null;
let mapTargets = [];
let mapStarted = false;
let initPromise = null;
let map = null;
let foodSafetyLayer = null;
let networkLayer = null;
let mapMode = "both";

function escapeHtml(value = "") {
  return String(value).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function showMessage(text, error = false) {
  const el = $("message"); el.textContent = text; el.classList.toggle("error", error); el.classList.remove("hidden");
}
function setView(view) {
  const mapView = view === "map";
  $("profile-view").classList.toggle("hidden", mapView);
  $("map-view").classList.toggle("hidden", !mapView);
  $("tab-profile").classList.toggle("active", !mapView);
  $("tab-map").classList.toggle("active", mapView);
  if (mapView) startMap();
}
function scoreClass(level, insufficient = false) {
  return insufficient ? "risk insufficient" : `risk ${String(level || "").toLowerCase()}`;
}
function categoryMarkup(scores = {}, evidence = {}) {
  return Object.entries(scores).map(([name, value]) => {
    const status = evidence[name] || "no_records";
    const display = value == null ? (status === "under_review" ? "Under review" : "No records") : `${Number(value).toFixed(1)} / 100`;
    return `<div class="category"><span>${escapeHtml(name)}</span><b class="${value == null ? "unavailable" : ""}">${display}</b></div>`;
  }).join("");
}
function setRiskCard(prefix, risk, demo = false) {
  const score = demo ? risk.overall_risk_score : risk?.overall_risk_score;
  const level = demo ? risk.risk_level : risk?.risk_level;
  const insufficient = !demo && risk?.assessment_status === "insufficient_evidence";
  $(`${prefix}risk`).className = scoreClass(level, insufficient || score == null);
  $(`${prefix}score`).textContent = score == null ? "—" : prefix === "map-" ? `${Math.round(score)}/100` : `${Math.round(score)}`;
  $(`${prefix}level`).textContent = demo ? `MOCK · ${String(level).toUpperCase()}` : insufficient ? "INSUFFICIENT" : level ? String(level).toUpperCase() : "UNAVAILABLE";
}
function renderProfileRisk(risk) {
  setRiskCard("", risk);
  const insufficient = risk.assessment_status === "insufficient_evidence";
  $("assessment-note").textContent = insufficient
    ? `Insufficient verified evidence. ${risk.verified_violations} verified incidents; ${risk.unverified_reports} report(s) remain under review. The arithmetic score is not a finding that the restaurant is safe.`
    : "Risk is calculated from verified inspection records.";
  $("assessment-note").classList.toggle("hidden", !insufficient);
  const categoryCount = Math.round(Number(risk.data_coverage_percent) * 8 / 100);
  $("coverage").textContent = `${categoryCount}/8 (${risk.data_coverage_percent}%)`;
  $("coverage-basis").textContent = risk.coverage_basis || "Coverage describes categories with records; categories without records are not evidence of safety.";
  $("mapping-coverage").textContent = `Issue mapping: ${risk.mapped_issues}/${risk.total_issues} records mapped (${risk.mapped_issue_coverage_percent}%).`;
  const parts = risk.score_components || {};
  const adjustment = Number(parts.recency_adjustment || 0);
  $("score-explanation").textContent = `Overall score = 25 baseline + ${Number(parts.verified_incident_contributions || 0).toFixed(1)} verified category points ${adjustment < 0 ? `− ${Math.abs(adjustment).toFixed(1)} inspection-age points` : `+ ${adjustment.toFixed(1)} inspection-age adjustment`} = ${Number(parts.final_score ?? risk.overall_risk_score).toFixed(1)} (capped at 100). Inspection age: ${risk.inspection_age_days ?? "unknown"} days.`;
  $("categories").innerHTML = categoryMarkup(risk.category_scores || {}, risk.category_evidence || {});
  $("factors").innerHTML = (risk.main_contributing_factors || []).map(value => `<li>${escapeHtml(value)}</li>`).join("") || "<li>No contributing factors reported.</li>";
}
async function init() {
  try {
    restaurants = await backend("/api/restaurants");
    restaurantDataLoaded = Array.isArray(restaurants);
    $("conn").textContent = "Connected";
    showMessage("Type a restaurant name or locality to begin.");
  } catch (error) { showMessage(`Backend unavailable: ${error.message}. Check Settings.`, true); }
}

$("search").addEventListener("input", () => {
  const query = $("search").value.trim().toLowerCase(), list = $("results"); list.replaceChildren();
  if (!query) return;
  const matches = restaurants.filter(r => `${r.restaurant_name} ${r.branch_locality} ${r.city}`.toLowerCase().includes(query)).slice(0, 8);
  if (!matches.length) { list.innerHTML = '<div class="result">No matching restaurants in available data.</div>'; return; }
  matches.forEach(restaurant => {
    const button = document.createElement("button"); button.className = "result";
    button.innerHTML = `${escapeHtml(restaurant.restaurant_name)}<small>${escapeHtml([restaurant.branch_locality, restaurant.city].filter(Boolean).join(", "))}</small>`;
    button.onclick = () => select(restaurant); list.append(button);
  });
});

async function select(restaurant) {
  selected = restaurant; setView("profile"); $("results").replaceChildren(); $("profile").classList.remove("hidden");
  $("name").textContent = restaurant.restaurant_name;
  $("location").textContent = [restaurant.branch_locality, restaurant.city].filter(Boolean).join(", ");
  $("categories").replaceChildren(); $("factors").replaceChildren(); $("history").textContent = "Loading…";
  $("report-card").classList.remove("hidden");
  $("assessment-note").classList.add("hidden");
  $("score").textContent = restaurant.latest_risk_score == null ? "—" : Math.round(restaurant.latest_risk_score);
  $("level").textContent = restaurant.latest_risk_level || "NO DATA";
  $("risk").className = scoreClass(restaurant.latest_risk_level, restaurant.latest_risk_score == null);
  try {
    const [risk, detail] = await Promise.all([
      backend(`/api/restaurants/${encodeURIComponent(restaurant.restaurant_id)}/risk`),
      backend(`/api/restaurants/${encodeURIComponent(restaurant.restaurant_id)}`)
    ]);
    renderProfileRisk(risk);
    $("assessed").textContent = new Date(risk.assessment_timestamp).toLocaleDateString();
    const history = (detail.inspections || []).slice().sort((a, b) => String(b.inspection_date).localeCompare(String(a.inspection_date)));
    $("history").innerHTML = history.length
      ? history.map(i => `<div class="history-row"><span>${escapeHtml(i.inspection_type || "Inspection")}<small>${escapeHtml(String(i.inspection_date || "Date unavailable").slice(0, 10))} · ${escapeHtml(i.verification_status || "Verification unavailable")}</small></span><b>${escapeHtml(i.hygiene_status || "—")}</b></div>`).join("")
      : "<p class='muted'>No inspection history available.</p>";
  } catch (error) {
    $("score").textContent = "—"; $("level").textContent = "UNAVAILABLE"; $("risk").className = "risk insufficient";
    $("assessment-note").textContent = `Risk assessment unavailable: ${error.message}`; $("assessment-note").classList.remove("hidden");
    $("history").textContent = `Inspection history unavailable: ${error.message}`;
  }
}

function validCoordinates(target) {
  const lat = Number(target.latitude), lng = Number(target.longitude);
  return Number.isFinite(lat) && Number.isFinite(lng) && lat >= -90 && lat <= 90 && lng >= -180 && lng <= 180;
}
function mapRiskLevel(target) {
  const risk = target.risk;
  if (!risk || risk.assessment_status === "insufficient_evidence" || risk.overall_risk_score == null) return "unknown";
  return String(risk.risk_level || "unknown").toLowerCase();
}
function makePopupLine(container, label, value) {
  const row = document.createElement("div"); row.className = "popup-data-row";
  const key = document.createElement("span"); key.textContent = label;
  const val = document.createElement("b"); val.textContent = value;
  row.append(key, val); container.append(row);
}
function restaurantPopupContent(target) {
  const root = document.createElement("div"); root.className = "restaurant-popup";
  const title = document.createElement("h2"); title.textContent = target.restaurant_name || "Restaurant";
  const locality = document.createElement("p"); locality.className = "popup-locality";
  locality.textContent = [target.branch_locality, target.city].filter(Boolean).join(", ") || "Locality unavailable";
  root.append(title, locality);
  const risk = target.risk;
  const score = Number(risk?.overall_risk_score);
  makePopupLine(root, "HYGIA risk score", Number.isFinite(score) ? `${Math.round(score)} / 100` : "Unavailable");
  const level = risk?.assessment_status === "insufficient_evidence" ? "Insufficient evidence" : risk?.risk_level || "Unavailable";
  const levelRow = document.createElement("div"); levelRow.className = "popup-data-row";
  const levelKey = document.createElement("span"); levelKey.textContent = "Classification";
  const levelValue = document.createElement("b"); levelValue.className = `popup-risk ${mapRiskLevel(target)}`; levelValue.textContent = level;
  levelRow.append(levelKey, levelValue); root.append(levelRow);
  const coverage = Number(risk?.data_coverage_percent);
  makePopupLine(root, "Data coverage", Number.isFinite(coverage) ? `${Math.round(coverage)}% · ${Math.round(coverage * 8 / 100)} of 8 categories` : "Unavailable");
  if (!risk) {
    const note = document.createElement("p"); note.className = "popup-note";
    note.textContent = "Risk assessment is unavailable. No score has been substituted."; root.append(note);
  }
  const action = document.createElement("button"); action.className = "popup-profile-action"; action.type = "button"; action.textContent = "View Full HYGIA Profile";
  action.addEventListener("click", () => { map?.closePopup(); select(target); });
  root.append(action);
  return root;
}
async function prepareMapTargets() {
  if (!restaurantDataLoaded) { mapTargets = []; return mapTargets; }
  const withCoordinates = restaurants.filter(validCoordinates);
  mapTargets = await Promise.all(withCoordinates.map(async restaurant => {
    let risk = null;
    try { risk = await backend(`/api/restaurants/${encodeURIComponent(restaurant.restaurant_id)}/risk`); }
    catch (_error) { /* Keep the backend location visible with an unavailable assessment. */ }
    return { ...restaurant, markerId: `api-${restaurant.restaurant_id}`, risk };
  }));
  return mapTargets;
}
function createClusterIcon(cluster) {
  const count = cluster.getChildCount();
  const size = count >= 20 ? "large" : count >= 10 ? "medium" : "small";
  return L.divIcon({ html: `<span>${count}</span>`, className: `restaurant-cluster ${size}`, iconSize: L.point(42, 42) });
}
function addRestaurantMarkers(targets) {
  foodSafetyLayer.clearLayers();
  targets.forEach(target => {
    const marker = L.marker([Number(target.latitude), Number(target.longitude)], {
      keyboard: true,
      icon: L.divIcon({ className: `restaurant-point ${mapRiskLevel(target)}`, html: `<span class="restaurant-point-core ${mapRiskLevel(target)}"></span>`, iconSize: [22, 22], iconAnchor: [11, 11] })
    });
    marker.on("add", () => marker.getElement()?.setAttribute("aria-label", `${target.restaurant_name}, ${target.branch_locality || "locality unavailable"}`));
    marker.bindPopup(restaurantPopupContent(target), { className: "hygia-popup", maxWidth: 320, minWidth: 270, autoPan: true, autoPanPadding: [24, 24], keepInView: true, closeButton: true });
    marker.addTo(foodSafetyLayer);
  });
}
const CONNECTIVITY_SAMPLES = [
  { type: "Wi-Fi", point: [17.391, 78.473] },
  { type: "4G", point: [17.371, 78.493] },
  { type: "5G", point: [17.405, 78.505] }
];
function connectivityPopupContent(sample) {
  const root = document.createElement("div"); root.className = "connectivity-popup";
  const title = document.createElement("h2"); title.textContent = "Connectivity sample"; root.append(title);
  makePopupLine(root, "Network type", sample.type);
  makePopupLine(root, "Availability", "Illustrative example; actual coverage unavailable");
  makePopupLine(root, "Provider", "Not supplied");
  makePopupLine(root, "Signal strength", "Not supplied");
  makePopupLine(root, "Data source", "HYGIA illustrative sample");
  makePopupLine(root, "Updated", "Not provided");
  return root;
}
function addNetworkMarkers() {
  networkLayer.clearLayers();
  CONNECTIVITY_SAMPLES.forEach(sample => {
    const icon = L.divIcon({ className: "network-point", html: `<span>${escapeHtml(sample.type)}</span>`, iconSize: [56, 30], iconAnchor: [28, 15] });
    L.marker(sample.point, { keyboard: true, zIndexOffset: 1000 })
      .setIcon(icon)
      .bindPopup(connectivityPopupContent(sample), { className: "hygia-popup connectivity-popup-shell", maxWidth: 310, minWidth: 270, autoPan: true, autoPanPadding: [24, 24], keepInView: true })
      .addTo(networkLayer);
  });
}
function setMapMode(mode) {
  mapMode = ["food", "network", "both"].includes(mode) ? mode : "both";
  document.querySelectorAll(".layer-mode").forEach(button => {
    const active = button.dataset.mode === mapMode;
    button.classList.toggle("active", active); button.setAttribute("aria-pressed", String(active));
  });
  $("network-notice").classList.toggle("hidden", mapMode === "food");
  if (!map) return;
  const showFood = mapMode === "food" || mapMode === "both";
  const showNetwork = mapMode === "network" || mapMode === "both";
  if (showFood && !map.hasLayer(foodSafetyLayer)) foodSafetyLayer.addTo(map);
  if (!showFood && map.hasLayer(foodSafetyLayer)) map.removeLayer(foodSafetyLayer);
  if (showNetwork && !map.hasLayer(networkLayer)) networkLayer.addTo(map);
  if (!showNetwork && map.hasLayer(networkLayer)) map.removeLayer(networkLayer);
}
async function startMap() {
  if (mapStarted) { window.setTimeout(() => map?.invalidateSize(), 100); return; }
  mapStarted = true;
  const status = $("map-status");
  status.classList.remove("error"); status.textContent = "Loading HYGIA restaurant assessments and OpenStreetMap tiles…";
  try {
    if (initPromise) await initPromise;
    map = L.map("map", { zoomControl: false, scrollWheelZoom: false, preferCanvas: true }).setView([HYDERABAD.lat, HYDERABAD.lng], 12);
    L.control.zoom({ position: "topright" }).addTo(map);
    let tileFailures = 0;
    const tiles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a>'
    }).addTo(map);
    tiles.on("tileerror", () => {
      tileFailures++;
      status.textContent = "OpenStreetMap tiles are unavailable. HYGIA data can still be viewed when the backend is connected.";
      status.classList.add("error");
    });
    foodSafetyLayer = L.markerClusterGroup({
      maxClusterRadius: 58,
      spiderfyOnMaxZoom: true,
      showCoverageOnHover: false,
      zoomToBoundsOnClick: true,
      removeOutsideVisibleBounds: true,
      iconCreateFunction: createClusterIcon
    });
    networkLayer = L.layerGroup();
    addNetworkMarkers();
    $("center-hyderabad").addEventListener("click", () => map.setView([HYDERABAD.lat, HYDERABAD.lng], 12));
    document.querySelectorAll(".layer-mode").forEach(button => button.addEventListener("click", () => setMapMode(button.dataset.mode)));
    const targets = await prepareMapTargets();
    addRestaurantMarkers(targets);
    setMapMode(mapMode);
    const noCoordinates = restaurantDataLoaded ? restaurants.length - targets.length : 0;
    if (!restaurantDataLoaded) {
      status.textContent = "HYGIA backend unavailable. Restaurant markers, scores and coverage cannot be shown. Network samples are illustrative only.";
      status.classList.add("error");
    } else if (!targets.length) {
      status.textContent = "The backend returned no restaurants with usable coordinates. No locations were inferred.";
      status.classList.add("error");
    } else {
      const unavailable = targets.filter(target => !target.risk).length;
      status.textContent = `${targets.length} backend restaurant(s) mapped with clustered markers${unavailable ? ` · ${unavailable} risk assessment(s) unavailable` : ""}${noCoordinates ? ` · ${noCoordinates} record(s) without usable coordinates omitted` : ""}.`;
      status.classList.remove("error");
    }
    window.setTimeout(() => map?.invalidateSize(), 120);
    if (tileFailures) status.classList.add("error");
  } catch (error) {
    status.textContent = `Map could not be initialized: ${error.message || "unknown error"}. Restaurant search remains available.`;
    status.classList.add("error"); mapStarted = false;
  }
}
$("tab-profile").addEventListener("click", () => setView("profile"));
$("tab-map").addEventListener("click", () => {
  if (dashboardMode) { setView("map"); return; }
  chrome.tabs.create({ url: chrome.runtime.getURL("popup/popup.html?view=map") });
});
$("settings").onclick = () => chrome.runtime.openOptionsPage();

$("submit-report").addEventListener("click", async () => {
  const text = $("complaint").value.trim(), button = $("submit-report");
  if (!selected) return;
  if (text.length < 10) { $("nlp-status").textContent = "Please enter at least 10 characters."; return; }
  button.disabled = true; $("nlp-status").textContent = "Classifying…";
  let prediction = null;
  try { const result = await nlpClassify(text); prediction = { predicted_category: result.predicted_category, model_confidence: result.model_confidence, prediction_status: result.prediction_status }; }
  catch { $("nlp-status").textContent = "NLP unavailable; submitting without classification."; }
  try {
    const record = await backend("/api/complaints", { method: "POST", body: JSON.stringify({ restaurant_id: selected.restaurant_id, complaint_text: text, prediction }) });
    $("complaint").value = ""; $("nlp-status").textContent = `Report ${record.complaint_id.slice(0, 8)} saved · Under Review · excluded from risk.`;
  } catch (error) { $("nlp-status").textContent = `Could not submit: ${error.message}`; }
  finally { button.disabled = false; }
});

initPromise = init();
if (dashboardMode) {
  document.documentElement.classList.add("map-dashboard");
  document.body.classList.add("map-dashboard");
  setView("map");
}
