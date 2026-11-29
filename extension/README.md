# HYGIA Chrome extension

Manifest V3 extension for viewing real HYGIA inspection data and submitting reports. Restaurant search downloads `GET /api/restaurants` and filters the returned records locally because the backend does not accept search parameters. The extension never invents restaurant or risk data.

## Install for development

1. Start the backend from the repository root: `uvicorn api.main:app --reload --host 127.0.0.1 --port 8000`.
2. Optional NLP classifier: from `nlp`, start its existing service using `uvicorn api.main:app --reload --host 127.0.0.1 --port 8001` (ensure its configured model artifacts are available).
3. Open `chrome://extensions`, enable Developer mode, choose **Load unpacked**, and select this `extension` directory.
4. Open the extension settings and set backend and NLP base URLs. Defaults are `http://127.0.0.1:8000` and `http://127.0.0.1:8001`. Save and use both connection checks.

The backend has explicit localhost CORS origins by default, with credentials disabled. For extension access, add the extension's `chrome-extension://<extension-id>` origin to comma-separated `HYGIA_CORS_ORIGINS` and restart the backend. In the current Chrome development profile, the unpacked extension ID is `plhghmnblnjbacibaplplmcgadaccdhc`, so the origin is `chrome-extension://plhghmnblnjbacibaplplmcgadaccdhc`. If Chrome assigns a different ID, use the ID shown on `chrome://extensions`. Keep `allow_credentials=False`; no cookies or service-role credentials are needed. The NLP service is separately configured and retains its repository CORS policy. Its classifier returns `predicted_category`, `model_confidence`, `prediction_status`, and `verification_status`; the extension stores classification metadata only. Every report remains **Under Review**, confidence is not verification, and reports are excluded from risk scores.

Complaint records are stored in `data/complaints_store.json` (override with `HYGIA_COMPLAINTS_STORE`). No Supabase schema change or service-role credential is used.

## Restaurant map

**Map discovery** opens a responsive full extension tab with Leaflet 1.9.4, Leaflet.markercluster 1.5.3 and OpenStreetMap raster tiles, centred on Hyderabad. Leaflet and its clustering plugin are packaged locally under `maps/vendor`; no Google Maps key, paid mapping API, or remote mapping JavaScript is needed. Nearby restaurants cluster together and can spiderfy when zoomed in. Map tiles use the standard `tile.openstreetmap.org` endpoint and visible attribution is shown on the map. The normal interactive view requests only visible tiles and honours browser caching. Follow the [OpenStreetMap tile usage policy](https://operations.osmfoundation.org/policies/tiles/); do not bulk fetch or download tiles for offline use.

Food-safety markers use only coordinate-bearing restaurant records and risk assessments returned by the configured HYGIA backend, including all returned Pista House and Paradise Biryani branches and other restaurants. A missing risk assessment remains unavailable. If the backend is unavailable or returns no usable coordinates, the food-safety layer does not invent restaurant locations or substitute scores.

The separate Network Connectivity layer contains three illustrative Wi-Fi, 4G and 5G samples. The layer-level notice identifies these positions and availability examples as simulated, not measured or live coverage. Provider, signal strength and update time are shown as unavailable when not supplied. The **Food Safety**, **Network Connectivity** and **Both** modes switch visibility independently. Connectivity never contributes to food-safety risk.

## Google Maps integration

On `https://www.google.com/maps/...`, the extension adds a floating HYGIA control and an in-page side panel. Restaurant records and selected profiles are requested from the configured HYGIA backend through the extension service worker; search filters HYGIA's own restaurant list locally. The panel does not read Google Maps result cards, reviews, addresses, or coordinates, and it never treats a Google result as a HYGIA match. A user explicitly chooses a HYGIA result before its profile is loaded.

The backend currently labels branch coordinates approximate/locality-level and not independently verified. For that reason, the Maps integration does not draw HYGIA markers over Google's map or use internal Google map APIs. It instead presents the actual backend profile in the panel. The selected record's full HYGIA assessment, eight categories, coverage, contributing factors, inspection history, and assessment metadata are shown there. Missing category evidence is displayed as **No evidence**, not zero risk. Official verified records and qualified/under-review information are labelled separately; unverified reports stay under review and are excluded from confirmed risk.

The manifest gives required access to Google Maps and the default local API hosts. When a different backend or NLP host is configured in Settings, Chrome requests optional access only to those configured service origins. Broad HTTP/HTTPS match patterns are optional declarations, not granted at install. No Google Maps API key or mapping secret is used.
