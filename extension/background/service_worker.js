import { backend } from "../lib/api_client.js";

chrome.runtime.onInstalled.addListener(() => {
  chrome.storage.local.get(["backendUrl", "nlpUrl"], (settings) => {
    chrome.storage.local.set({
      backendUrl: settings.backendUrl || "http://127.0.0.1:8000",
      nlpUrl: settings.nlpUrl || "http://127.0.0.1:8001"
    });
  });
});

let restaurantCache = null;
let restaurantCacheAt = 0;
const RESTAURANT_CACHE_MS = 20_000;

function isGoogleMapsSender(sender) {
  try {
    const page = new URL(sender?.url || sender?.tab?.url || "");
    return page.hostname === "www.google.com" && page.pathname.startsWith("/maps");
  } catch (_error) { return false; }
}

async function listRestaurants() {
  if (restaurantCache && Date.now() - restaurantCacheAt < RESTAURANT_CACHE_MS) return restaurantCache;
  const records = await backend("/api/restaurants");
  if (!Array.isArray(records)) throw new Error("Restaurant service returned an unexpected response.");
  restaurantCache = records;
  restaurantCacheAt = Date.now();
  return records;
}

async function getRestaurantProfile(restaurantId) {
  if (typeof restaurantId !== "string" || !restaurantId.trim() || restaurantId.length > 160) {
    throw new Error("Select a restaurant from HYGIA results.");
  }
  const restaurants = await listRestaurants();
  const restaurant = restaurants.find(item => item.restaurant_id === restaurantId);
  if (!restaurant) throw new Error("That restaurant is no longer available in HYGIA records.");
  const pathId = encodeURIComponent(restaurant.restaurant_id);
  const [risk, detail] = await Promise.all([
    backend(`/api/restaurants/${pathId}/risk`),
    backend(`/api/restaurants/${pathId}`)
  ]);
  return { restaurant, risk, detail };
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (!isGoogleMapsSender(sender)) return false;
  if (message?.type === "HYGIA_MAP_LIST_RESTAURANTS") {
    listRestaurants().then(data => sendResponse({ ok: true, data }))
      .catch(error => sendResponse({ ok: false, error: `Backend unavailable: ${error.message}` }));
    return true;
  }
  if (message?.type === "HYGIA_MAP_GET_PROFILE") {
    getRestaurantProfile(message.restaurantId).then(data => sendResponse({ ok: true, data }))
      .catch(error => sendResponse({ ok: false, error: error.message || "Unable to load the HYGIA profile." }));
    return true;
  }
  return false;
});
