import { MOCK_RESTAURANTS, MOCK_STATS } from "./mock-data";
import type { PlatformStats, Restaurant } from "./types";

const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK !== "false";
const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });

  if (!res.ok) {
    throw new Error(`Request failed (${res.status}) for ${path}`);
  }

  return res.json() as Promise<T>;
}

/** Full public restaurant list */
export async function getRestaurants(): Promise<Restaurant[]> {
  if (USE_MOCK) return MOCK_RESTAURANTS;
  return get<Restaurant[]>("/restaurants");
}

/** Single restaurant by ID */
export async function getRestaurant(
  id: string
): Promise<Restaurant | null> {
  const restaurants = await getRestaurants();
  return restaurants.find((restaurant) => restaurant.id === id) ?? null;
}

/** Featured restaurants */
export async function getFeaturedRestaurants(): Promise<Restaurant[]> {
  if (USE_MOCK) return MOCK_RESTAURANTS.slice(0, 6);
  return get<Restaurant[]>("/restaurants?featured=true");
}

/** Public platform statistics */
export async function getPlatformStats(): Promise<PlatformStats> {
  if (USE_MOCK) return MOCK_STATS;
  return get<PlatformStats>("/stats/public");
}
