import { MOCK_RESTAURANTS, MOCK_STATS } from "./mock-data";
import type { PlatformStats, Restaurant } from "./types";

/**
 * Mock mode is ON unless NEXT_PUBLIC_USE_MOCK=false.
 * Backend endpoints needed for integration are listed next to each function.
 * They are PROPOSED, not confirmed. Match them to your FastAPI contract.
 */
const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK !== "false";
const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`Request failed (${res.status}) for ${path}`);
  return res.json() as Promise<T>;
}

/** Needs: GET /restaurants?featured=true -> Restaurant[] */
export async function getFeaturedRestaurants(): Promise<Restaurant[]> {
  if (USE_MOCK) return MOCK_RESTAURANTS.slice(0, 6);
  return get<Restaurant[]>("/restaurants?featured=true");
}

/** Needs: GET /stats/public -> PlatformStats */
export async function getPlatformStats(): Promise<PlatformStats> {
  if (USE_MOCK) return MOCK_STATS;
  return get<PlatformStats>("/stats/public");
}