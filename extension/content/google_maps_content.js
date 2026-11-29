(() => {
  const HOST = "www.google.com";
  if (location.hostname !== HOST || !location.pathname.startsWith("/maps")) return;
  const ROOT_ID = "hygia-maps-overlay-root";
  if (document.getElementById(ROOT_ID)) return;

  const state = { open: false, restaurants: null, selectedId: null, request: 0 };
  const root = document.createElement("div");
  root.id = ROOT_ID;
  root.className = "hygia-maps-root";
  root.innerHTML = `
    <button class="hygia-maps-launch" type="button" aria-expanded="false" aria-label="Open HYGIA restaurant safety panel"><span class="hygia-maps-mark">H</span><span>HYGIA</span></button>
    <aside class="hygia-maps-panel" aria-label="HYGIA food safety intelligence" hidden>
      <header class="hygia-maps-header"><div class="hygia-maps-brand"><span class="hygia-maps-mark">H</span><span><b>HYGIA</b><small>FOOD SAFETY INTELLIGENCE</small></span></div><button class="hygia-maps-close" type="button" aria-label="Close HYGIA panel">×</button></header>
      <div class="hygia-maps-notice">Choose a record from HYGIA. Google Maps results are not automatically matched.</div>
      <label class="hygia-maps-search-wrap"><span>Search HYGIA restaurants</span><input class="hygia-maps-search" type="search" placeholder="Pista House, Paradise Biryani…" autocomplete="off"></label>
      <div class="hygia-maps-results" aria-live="polite"><div class="hygia-maps-state">Open the panel to load HYGIA records.</div></div>
      <section class="hygia-maps-profile" hidden></section>
      <footer class="hygia-maps-footer">Independent HYGIA records · No Google listing data is collected</footer>
    </aside>`;
  (document.documentElement || document.body).append(root);
  const panel = root.querySelector(".hygia-maps-panel");
  const launch = root.querySelector(".hygia-maps-launch");
  const results = root.querySelector(".hygia-maps-results");
  const search = root.querySelector(".hygia-maps-search");
  const profile = root.querySelector(".hygia-maps-profile");
  const categories = ["Pest Risk", "Expired Food Risk", "Food Contamination Risk", "Food Storage Risk", "Kitchen Hygiene Risk", "Staff Hygiene Risk", "Water Contamination Risk", "Food Adulteration Risk"];
  const el = (tag, cls, text) => { const node = document.createElement(tag); if (cls) node.className = cls; if (text !== undefined) node.textContent = String(text); return node; };
  const clean = value => value == null || value === "" || value === "nan" ? "Unavailable" : String(value);
  const scoreClass = level => ({ Critical: "critical", High: "high", Moderate: "moderate", Low: "low" }[level] || "unknown");
  const request = message => new Promise(resolve => {
    if (!chrome?.runtime?.id) return resolve({ ok: false, error: "HYGIA extension connection is unavailable. Reload the extension and this tab." });
    chrome.runtime.sendMessage(message, response => {
      if (chrome.runtime.lastError) resolve({ ok: false, error: chrome.runtime.lastError.message });
      else resolve(response || { ok: false, error: "No response from HYGIA service worker." });
    });
  });

  function setState(container, text, kind = "") { container.replaceChildren(el("div", `hygia-maps-state ${kind}`, text)); }
  function show(open) { state.open = open; panel.hidden = !open; launch.setAttribute("aria-expanded", String(open)); launch.setAttribute("aria-label", open ? "Close HYGIA panel" : "Open HYGIA restaurant safety panel"); if (open && !state.restaurants) loadRestaurants(); if (open) search.focus({ preventScroll: true }); }
  function renderResults() {
    if (!Array.isArray(state.restaurants)) return;
    const needle = search.value.trim().toLocaleLowerCase();
    const items = (state.restaurants || []).filter(item => `${item.restaurant_name || ""} ${item.branch_locality || ""} ${item.city || ""}`.toLocaleLowerCase().includes(needle));
    results.replaceChildren();
    if (!items.length) { setState(results, needle ? "No HYGIA restaurant record matches that search." : "No restaurant records are available.", "empty"); return; }
    const list = el("div", "hygia-maps-result-list");
    items.slice(0, 80).forEach(item => {
      const button = el("button", "hygia-maps-result"); button.type = "button";
      const copy = el("span", "hygia-maps-result-copy"); copy.append(el("b", "", clean(item.restaurant_name)), el("small", "", [item.branch_locality, item.city].filter(Boolean).join(" · ") || "Location unavailable"));
      const score = Number.isFinite(Number(item.latest_risk_score)) ? `${Number(item.latest_risk_score).toFixed(0)}` : "—";
      const badge = el("span", `hygia-maps-badge ${scoreClass(item.latest_risk_level)}`, score); badge.setAttribute("aria-label", `${score} out of 100, ${clean(item.latest_risk_level)} risk`);
      button.append(copy, badge); button.addEventListener("click", () => loadProfile(item.restaurant_id)); list.append(button);
    });
    results.append(list);
  }
  async function loadRestaurants() {
    setState(results, "Loading HYGIA restaurant records…");
    const response = await request({ type: "HYGIA_MAP_LIST_RESTAURANTS" });
    if (!response?.ok || !Array.isArray(response.data)) { setState(results, response?.error || "Backend unavailable. Check HYGIA connection settings.", "error"); return; }
    state.restaurants = response.data; renderResults();
  }
  function section(title) { const node = el("section", "hygia-maps-section"); node.append(el("h3", "", title)); return node; }
  function renderProfile(data) {
    const { restaurant, risk, detail } = data;
    const info = detail?.restaurant || restaurant;
    const inspections = Array.isArray(detail?.inspections) ? detail.inspections : [];
    profile.replaceChildren(); profile.hidden = false;
    const head = el("div", "hygia-maps-profile-head");
    const name = el("div", "hygia-maps-profile-name"); name.append(el("h2", "", clean(info.restaurant_name || restaurant.restaurant_name)), el("p", "", [info.branch_locality, info.city].filter(Boolean).join(" · ") || "Location unavailable"));
    const score = Number(risk?.overall_risk_score);
    const riskLevel = clean(risk?.risk_level);
    const summary = el("div", "hygia-maps-risk-summary");
    summary.append(el("strong", "hygia-maps-score", Number.isFinite(score) ? `${score.toFixed(0)}` : "—"), el("span", `hygia-maps-risk-label ${scoreClass(riskLevel)}`, riskLevel));
    const scoreLine = el("small", "", "Overall HYGIA score / 100"); summary.append(scoreLine); head.append(name, summary); profile.append(head);

    const cover = section("Data coverage");
    const coverage = Number(risk?.data_coverage_percent);
    cover.append(el("p", "hygia-maps-coverage", Number.isFinite(coverage) ? `${coverage.toFixed(0)}%` : "Unavailable"), el("p", "hygia-maps-muted", clean(risk?.coverage_basis || "Coverage definition unavailable.")));
    profile.append(cover);

    const categorySection = section("Food safety categories");
    const grid = el("div", "hygia-maps-category-grid");
    categories.forEach(category => {
      const card = el("div", "hygia-maps-category"); card.append(el("span", "", category));
      const evidence = risk?.category_evidence?.[category]; const value = risk?.category_scores?.[category];
      const numericValue = Number(value);
      const hasScore = value !== null && value !== undefined && Number.isFinite(numericValue);
      const absent = evidence === "no_records" || !hasScore;
      card.append(el("b", absent ? "hygia-maps-unavailable" : "", absent ? "No evidence" : `${numericValue.toFixed(0)} / 100`));
      grid.append(card);
    }); categorySection.append(grid); profile.append(categorySection);

    const factor = section("Assessment factors");
    const factorList = Array.isArray(risk?.main_contributing_factors) ? risk.main_contributing_factors : [];
    if (factorList.length) { const ul = el("ul", "hygia-maps-list"); factorList.forEach(item => ul.append(el("li", "", item))); factor.append(ul); }
    else factor.append(el("p", "hygia-maps-muted", "No contributing factors returned by the assessment."));
    const components = risk?.score_components;
    if (components && [components.baseline, components.verified_incident_contributions, components.recency_adjustment, components.final_score].every(value => Number.isFinite(Number(value)))) {
      const math = `${Number(components.baseline)} baseline + ${Number(components.verified_incident_contributions)} verified incident contribution ${Number(components.recency_adjustment) < 0 ? "−" : "+"} ${Math.abs(Number(components.recency_adjustment))} recency adjustment = ${Number(components.final_score)} final score`;
      factor.append(el("p", "hygia-maps-muted", `Score components: ${math}. Confirmed risk is capped at 100 where applicable.`));
    } else {
      factor.append(el("p", "hygia-maps-muted", "The overall score is the backend HYGIA assessment. Component-level arithmetic is unavailable for this response."));
    }
    factor.append(el("p", "hygia-maps-muted", `${clean(risk?.verified_violations)} verified incident(s) · ${clean(risk?.unverified_reports)} unverified report(s). Unverified reports remain under review and are excluded from confirmed risk.`));
    profile.append(factor);

    const history = section("Inspection history");
    if (!inspections.length) history.append(el("p", "hygia-maps-muted", "No inspection history is available."));
    inspections.forEach(record => {
      const item = el("article", "hygia-maps-inspection");
      const verified = String(record.verification_status || record.overall_verification || "").toLowerCase() === "verified";
      const synthetic = record.data_is_synthetic === true;
      const official = verified && [record.evidence_type, record.inspection_type, record.source_type].some(value => /official|enforcement/i.test(String(value || "")));
      const status = synthetic ? "Illustrative record" : official ? "Official inspection evidence · Verified" : verified ? `Verified HYGIA record · ${clean(record.source_type || record.evidence_type || "source type unavailable")}` : "Qualified-use information · Verification status not confirmed";
      item.append(el("b", "", `${clean(record.inspection_date || record.record_date)} · ${clean(record.inspection_type || "Inspection")}`), el("small", "", status));
      if (record.hygiene_status) item.append(el("p", "", record.hygiene_status));
      if (record.violations_reported) item.append(el("p", "hygia-maps-muted", record.violations_reported));
      if (record.corrective_action_status) item.append(el("small", "", `Corrective action: ${record.corrective_action_status}`));
      if (record.verified_source_url && verified) { const a = el("a", "hygia-maps-source", "View cited source"); a.href = record.verified_source_url; a.target = "_blank"; a.rel = "noopener noreferrer"; item.append(a); }
      history.append(item);
    }); profile.append(history);
    const meta = section("Assessment"); meta.append(el("p", "hygia-maps-muted", `Assessed ${clean(risk?.assessment_timestamp)} · Source: ${clean(risk?.data_source)}`)); profile.append(meta);
    const full = el("button", "hygia-maps-full-profile", "View Full HYGIA Profile"); full.type = "button";
    full.addEventListener("click", () => { profile.scrollIntoView({ behavior: "smooth", block: "start" }); full.textContent = "Full profile shown above"; });
    profile.prepend(full);
  }
  async function loadProfile(id) {
    state.selectedId = id; const current = ++state.request; profile.hidden = false; setState(profile, "Loading risk assessment and inspection evidence…");
    const response = await request({ type: "HYGIA_MAP_GET_PROFILE", restaurantId: id });
    if (current !== state.request) return;
    if (!response?.ok) { setState(profile, response?.error || "Unable to load this HYGIA profile.", "error"); return; }
    renderProfile(response.data);
  }
  launch.addEventListener("click", () => show(!state.open));
  root.querySelector(".hygia-maps-close").addEventListener("click", () => show(false));
  search.addEventListener("input", renderResults);
  const onPageHide = () => { state.request++; root.remove(); window.removeEventListener("pagehide", onPageHide); };
  window.addEventListener("pagehide", onPageHide, { once: true });
})();
