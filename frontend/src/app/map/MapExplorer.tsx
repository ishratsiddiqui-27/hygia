"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useMemo, useState } from "react";
import type { ReactNode } from "react";
import {
  ArrowDownRight,
  ArrowUpRight,
  ExternalLink,
  MapPin,
  Search,
  ShieldAlert,
  ShieldCheck,
  SlidersHorizontal,
  Utensils,
} from "lucide-react";

import seed from "@/data/seed.json";
import type { MapRestaurant } from "./MapCanvas";

const MapCanvas = dynamic(() => import("./MapCanvas"), {
  ssr: false,
  loading: () => (
    <div className="flex min-h-[480px] items-center justify-center rounded-2xl border border-line bg-[#eeede4]">
      <div className="text-center">
        <MapPin className="mx-auto h-8 w-8 animate-pulse text-forest" />
        <p className="mt-3 text-sm text-muted">Loading restaurant map...</p>
      </div>
    </div>
  ),
});

type Filter = "all" | "inspected" | "no-record";

const restaurants = seed.restaurants as MapRestaurant[];

function getLatestEvent(restaurant: MapRestaurant) {
  return [...restaurant.events].sort((a, b) =>
    b.date.localeCompare(a.date)
  )[0];
}

function formatDate(date: string) {
  const parsed = new Date(date);
  if (Number.isNaN(parsed.getTime())) return date;

  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(parsed);
}

export function MapExplorer() {
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState<Filter>("all");
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const filteredRestaurants = useMemo(() => {
    const query = search.trim().toLowerCase();

    return restaurants.filter((restaurant) => {
      const matchesSearch =
        !query ||
        restaurant.name.toLowerCase().includes(query) ||
        restaurant.locality.toLowerCase().includes(query) ||
        restaurant.city.toLowerCase().includes(query);

      const hasRecords = restaurant.events.length > 0;

      const matchesFilter =
        filter === "all" ||
        (filter === "inspected" && hasRecords) ||
        (filter === "no-record" && !hasRecords);

      return matchesSearch && matchesFilter;
    });
  }, [search, filter]);

  return (
    <div className="min-h-screen bg-cream">
      <section className="border-b border-line bg-[#f1efe5]">
        <div className="mx-auto max-w-[1440px] px-5 py-12 sm:px-8 lg:px-12">
          <div className="flex flex-col justify-between gap-8 lg:flex-row lg:items-end">
            <div className="max-w-2xl">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[.17em] text-sage">
                <span className="h-2 w-2 rounded-full bg-sage" />
                HYGIA intelligence
              </div>

              <h1 className="mt-5 font-serif text-4xl leading-tight text-forest sm:text-5xl">
                Food safety,
                <br />
                <span className="italic text-[#829986]">
                  mapped locally.
                </span>
              </h1>

              <p className="mt-5 max-w-xl text-sm leading-7 text-muted sm:text-base">
                Explore restaurant branches across Hyderabad and discover
                publicly available inspection information, reported
                findings and source references.
              </p>
            </div>

            <div className="max-w-sm border-l-2 border-amber pl-5">
              <p className="text-xs font-semibold uppercase tracking-wider text-forest">
                An important distinction
              </p>
              <p className="mt-2 text-sm leading-6 text-muted">
                Map pins indicate approximate localities, not exact
                premises. A published record is not a live assessment
                of a restaurant&apos;s current condition.
              </p>
            </div>
          </div>
        </div>
      </section>

      <main className="mx-auto max-w-[1440px] px-5 py-9 sm:px-8 lg:px-12">
        <div className="mb-8 grid grid-cols-1 gap-3 sm:grid-cols-3">
          <StatCard
            icon={<Utensils size={19} />}
            label="Restaurant branches"
            value={restaurants.length}
            note="Listed in the public dataset"
          />
          <StatCard
            icon={<ShieldCheck size={19} />}
            label="Inspection events"
            value={seed.stats.inspectionEventsPublishable}
            note="Publishable events in the source dataset"
          />
          <StatCard
            icon={<MapPin size={19} />}
            label="Mapped locations"
            value={
              restaurants.filter(
                (r) =>
                  Number.isFinite(r.latitude) &&
                  Number.isFinite(r.longitude)
              ).length
            }
            note="Approximate area-level coordinates"
          />
        </div>

        <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_370px]">
          <section className="min-w-0">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="font-serif text-2xl text-forest">
                  Hyderabad overview
                </h2>
                <p className="mt-1 text-xs text-muted">
                  Select a marker to explore a restaurant.
                </p>
              </div>

              <span className="rounded-full border border-line bg-white px-3 py-1.5 text-xs text-muted">
                <span className="mr-2 inline-block h-2 w-2 rounded-full bg-forest" />
                Restaurant location
              </span>
            </div>

            <div className="h-[480px] lg:h-[620px]">
              <MapCanvas restaurants={filteredRestaurants} />
            </div>

            <div className="mt-4 flex items-start gap-3 rounded-xl border border-amber/30 bg-amber-100/50 p-4">
              <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-amber" />
              <p className="text-xs leading-5 text-muted">
                <strong className="text-forest">
                  Location accuracy:
                </strong>{" "}
                Coordinates are approximate locality-level references
                from the dataset. They must not be used for navigation
                to a restaurant entrance or for identifying an exact
                property.
              </p>
            </div>
          </section>

          <aside className="min-w-0">
            <div className="rounded-2xl border border-line bg-white p-5">
              <div className="flex items-center justify-between">
                <h2 className="font-serif text-xl text-forest">
                  Explore branches
                </h2>
                <SlidersHorizontal size={17} className="text-muted" />
              </div>

              <p className="mt-1 text-xs text-muted">
                Search by restaurant or locality.
              </p>

              <div className="relative mt-5">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
                <input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search restaurants..."
                  className="w-full rounded-xl border border-line bg-cream py-3 pl-10 pr-3 text-sm text-ink outline-none transition focus:border-forest"
                />
              </div>

              <div className="mt-4 grid grid-cols-3 gap-1 rounded-xl bg-cream p-1">
                {(
                  [
                    ["all", "All"],
                    ["inspected", "Records"],
                    ["no-record", "No record"],
                  ] as const
                ).map(([value, label]) => (
                  <button
                    key={value}
                    onClick={() => setFilter(value)}
                    className={`rounded-lg px-2 py-2 text-[11px] font-semibold transition ${
                      filter === value
                        ? "bg-forest text-white shadow-sm"
                        : "text-muted hover:text-forest"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>

              <div className="mt-5 flex items-center justify-between border-b border-line pb-3">
                <span className="text-xs font-semibold uppercase tracking-wider text-muted">
                  Results
                </span>
                <span className="text-xs font-semibold text-forest">
                  {filteredRestaurants.length} branches
                </span>
              </div>

              <div className="mt-2 max-h-[490px] space-y-2 overflow-y-auto pr-1">
                {filteredRestaurants.map((restaurant) => {
                  const latest = getLatestEvent(restaurant);
                  const isSelected = selectedId === restaurant.id;

                  return (
                    <button
                      key={restaurant.id}
                      onClick={() =>
                        setSelectedId(isSelected ? null : restaurant.id)
                      }
                      className={`w-full rounded-xl border p-3 text-left transition ${
                        isSelected
                          ? "border-forest bg-[#edf1eb]"
                          : "border-transparent bg-cream hover:border-line"
                      }`}
                    >
                      <div className="flex items-start gap-3">
                        <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-sage-100 text-forest">
                          <MapPin size={17} />
                        </div>

                        <div className="min-w-0 flex-1">
                          <p className="text-sm font-semibold text-forest">
                            {restaurant.name}
                          </p>
                          <p className="mt-1 text-xs text-muted">
                            {restaurant.locality}, {restaurant.city}
                          </p>

                          <div className="mt-2 flex items-center gap-1.5">
                            <span
                              className={`h-1.5 w-1.5 rounded-full ${
                                latest ? "bg-sage" : "bg-amber"
                              }`}
                            />
                            <span className="text-[10px] text-muted">
                              {latest
                                ? "Published inspection record"
                                : "No published record"}
                            </span>
                          </div>

                          {latest && (
                            <p className="mt-1 text-[10px] text-muted">
                              Latest: {formatDate(latest.date)}
                            </p>
                          )}
                        </div>

                        <ArrowDownRight
                          size={16}
                          className={`shrink-0 text-muted transition ${
                            isSelected ? "rotate-[-90deg]" : ""
                          }`}
                        />
                      </div>

                      {isSelected && (
                        <div className="mt-3 border-t border-line pt-3">
                          {latest && (
                            <>
                              <p className="text-xs font-semibold text-forest">
                                {latest.hygieneStatus}
                              </p>
                              <p className="mt-1 text-[11px] leading-5 text-muted">
                                {latest.violations}
                              </p>
                              <p className="mt-2 text-[10px] text-muted">
                                Verification: {latest.verification}
                              </p>
                            </>
                          )}

                          <Link
                            href={`/restaurants/${restaurant.id}`}
                            onClick={(e) => e.stopPropagation()}
                            className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-forest underline underline-offset-4"
                          >
                            View full profile
                            <ExternalLink size={12} />
                          </Link>
                        </div>
                      )}
                    </button>
                  );
                })}

                {filteredRestaurants.length === 0 && (
                  <div className="py-12 text-center">
                    <Search className="mx-auto h-7 w-7 text-sage" />
                    <p className="mt-3 text-sm font-medium text-forest">
                      No branches found
                    </p>
                    <p className="mt-1 text-xs text-muted">
                      Try another restaurant or locality.
                    </p>
                  </div>
                )}
              </div>
            </div>

            <div className="mt-4 rounded-2xl border border-line bg-[#edf0e9] p-5">
              <div className="flex items-center gap-2">
                <ShieldAlert size={17} className="text-forest" />
                <h3 className="text-sm font-semibold text-forest">
                  Data transparency
                </h3>
              </div>
              <p className="mt-2 text-xs leading-6 text-muted">
                Inspection records are historical source records.
                They do not establish present-day compliance.
                Citizen submissions are not displayed as verified
                inspections.
              </p>
              <Link
                href="/about"
                className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-forest underline underline-offset-4"
              >
                How HYGIA works
                <ArrowUpRight size={13} />
              </Link>
            </div>
          </aside>
        </div>

        <section className="mt-10 border-t border-line pt-7">
          <p className="text-xs font-semibold uppercase tracking-[.16em] text-sage">
            About this dataset
          </p>
          <div className="mt-4 grid gap-6 md:grid-cols-3">
            <Method
              title="Publicly sourced"
              text="Inspection events are drawn from the curated source workbook and published only when eligible for public display."
            />
            <Method
              title="Historical context"
              text="Each record represents an event at a point in time. It is not a guarantee of current restaurant conditions."
            />
            <Method
              title="No invented scores"
              text="HYGIA displays official scores only when supplied by the underlying source. It does not manufacture restaurant ratings."
            />
          </div>
        </section>
      </main>
    </div>
  );
}

function StatCard({
  icon,
  label,
  value,
  note,
}: {
  icon: ReactNode;
  label: string;
  value: number;
  note: string;
}) {
  return (
    <div className="rounded-2xl border border-line bg-white p-5">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-muted">{label}</span>
        <span className="text-sage">{icon}</span>
      </div>
      <p className="mt-3 font-serif text-3xl text-forest">{value}</p>
      <p className="mt-1 text-[11px] text-muted">{note}</p>
    </div>
  );
}

function Method({ title, text }: { title: string; text: string }) {
  return (
    <div className="border-l-2 border-sage pl-4">
      <h3 className="text-sm font-semibold text-forest">{title}</h3>
      <p className="mt-2 text-xs leading-6 text-muted">{text}</p>
    </div>
  );
}