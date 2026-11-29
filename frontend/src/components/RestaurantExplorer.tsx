
"use client";

import { useMemo, useState } from "react";
import { Search } from "lucide-react";
import { RestaurantCard } from "@/components/RestaurantCard";
import type { Restaurant } from "@/lib/types";

export function RestaurantExplorer({
  restaurants,
}: {
  restaurants: Restaurant[];
}) {
  const [query, setQuery] = useState("");
  const [area, setArea] = useState("all");
  const [onlyWithRecords, setOnlyWithRecords] = useState(false);

  const areas = useMemo(
    () =>
      Array.from(
        new Set(restaurants.map((r) => r.area).filter(Boolean))
      ).sort(),
    [restaurants]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();

    return restaurants.filter((r) => {
      if (onlyWithRecords && r.inspectionRecordCount === 0) return false;
      if (area !== "all" && r.area !== area) return false;

      return `${r.name} ${r.area} ${r.cuisine}`
        .toLowerCase()
        .includes(q);
    });
  }, [restaurants, query, area, onlyWithRecords]);

  const field =
    "h-11 rounded-md border border-line bg-white px-3 text-sm text-ink placeholder:text-muted";

  return (
    <div>
      <div className="grid gap-3 rounded-lg border border-line bg-white p-4 md:grid-cols-[1fr_220px_auto] md:items-center">
        <div className="relative">
          <Search
            className="pointer-events-none absolute left-3 top-3.5 h-4 w-4 text-muted"
            aria-hidden
          />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by restaurant, cuisine or area"
            aria-label="Search restaurants"
            className={`${field} w-full pl-9`}
          />
        </div>

        <select
          value={area}
          onChange={(e) => setArea(e.target.value)}
          aria-label="Filter by area"
          className={field}
        >
          <option value="all">All areas</option>
          {areas.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>

        <label className="flex items-center gap-2 text-sm text-muted">
          <input
            type="checkbox"
            checked={onlyWithRecords}
            onChange={(e) => setOnlyWithRecords(e.target.checked)}
            className="h-4 w-4 accent-[#183d32]"
          />
          Only with inspection records
        </label>
      </div>

      <p className="mt-4 text-sm text-muted" aria-live="polite">
        Showing {filtered.length} of {restaurants.length} restaurants
      </p>

      {filtered.length === 0 ? (
        <div className="mt-6 rounded-lg border border-line bg-white p-10 text-center">
          <p className="font-medium text-forest">
            No restaurants match your search.
          </p>
          <p className="mt-1 text-sm text-muted">
            Try a different name or clear the filters.
          </p>
        </div>
      ) : (
        <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((restaurant) => (
            <RestaurantCard
              key={restaurant.id}
              restaurant={restaurant}
            />
          ))}
        </div>
      )}
    </div>
  );
}
