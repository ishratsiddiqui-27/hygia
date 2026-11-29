"use client";

import { useMemo } from "react";
import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  ZoomControl,
} from "react-leaflet";
import L from "leaflet";
import Link from "next/link";

export interface MapRestaurant {
  id: string;
  name: string;
  locality: string;
  city: string;
  latitude: number;
  longitude: number;
  coordinatesApproximate: boolean;
  events: {
    key: string;
    date: string;
    authority: string;
    inspectionType: string;
    hygieneStatus: string;
    verification: string;
    violations: string;
    actionTaken: string;
    sourceName: string;
    sourceUrl: string | null;
  }[];
}

interface Props {
  restaurants: MapRestaurant[];
}

const restaurantIcon = L.divIcon({
  className: "hygia-map-marker",
  html: `
    <div style="
      width: 34px;
      height: 34px;
      background: #183d32;
      border: 3px solid #f7f5ed;
      border-radius: 50% 50% 50% 4px;
      transform: rotate(-45deg);
      box-shadow: 0 3px 12px rgba(24,61,50,.3);
      display: flex;
      align-items: center;
      justify-content: center;
    ">
      <div style="
        width: 9px;
        height: 9px;
        background: #d69b43;
        border-radius: 50%;
      "></div>
    </div>
  `,
  iconSize: [34, 34],
  iconAnchor: [17, 34],
  popupAnchor: [0, -34],
});

function formatDate(date: string) {
  if (!date) return "Date unavailable";

  const parsed = new Date(date);
  if (Number.isNaN(parsed.getTime())) return date;

  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(parsed);
}

export default function MapCanvas({ restaurants }: Props) {
  const validRestaurants = useMemo(
    () =>
      restaurants.filter(
        (restaurant) =>
          Number.isFinite(restaurant.latitude) &&
          Number.isFinite(restaurant.longitude) &&
          restaurant.latitude >= -90 &&
          restaurant.latitude <= 90 &&
          restaurant.longitude >= -180 &&
          restaurant.longitude <= 180
      ),
    [restaurants]
  );

  return (
    <div className="relative h-full min-h-[480px] w-full overflow-hidden rounded-2xl border border-line bg-[#e8e8df]">
      <MapContainer
        center={[17.4326, 78.4071]}
        zoom={12}
        scrollWheelZoom
        zoomControl={false}
        className="h-full min-h-[480px] w-full"
        style={{ background: "#e8e8df" }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <ZoomControl position="bottomright" />

        {validRestaurants.map((restaurant) => {
          const latestEvent = [...restaurant.events].sort((a, b) =>
            b.date.localeCompare(a.date)
          )[0];

          return (
            <Marker
              key={restaurant.id}
              position={[restaurant.latitude, restaurant.longitude]}
              icon={restaurantIcon}
            >
              <Popup minWidth={230} maxWidth={280}>
                <div className="font-sans text-[#1e2a25]">
                  <p className="text-[10px] font-semibold uppercase tracking-[.15em] text-[#698274]">
                    Restaurant branch
                  </p>

                  <h3 className="mt-1 text-base font-semibold">
                    {restaurant.name}
                  </h3>

                  <p className="mt-1 text-xs text-gray-600">
                    {restaurant.locality}, {restaurant.city}
                  </p>

                  <div className="my-3 border-t border-gray-200" />

                  {latestEvent ? (
                    <>
                      <p className="text-[10px] font-semibold uppercase tracking-wider text-gray-500">
                        Latest published inspection record
                      </p>
                      <p className="mt-1 text-sm font-medium">
                        {latestEvent.hygieneStatus}
                      </p>
                      <p className="mt-1 text-xs text-gray-600">
                        {formatDate(latestEvent.date)} · {latestEvent.verification}
                      </p>
                    </>
                  ) : (
                    <p className="text-xs text-gray-600">
                      No published inspection record available.
                    </p>
                  )}

                  <p className="mt-3 text-[10px] text-amber-800">
                    Approximate area-level location
                  </p>

                  <Link
                    href={`/restaurants/${restaurant.id}`}
                    className="mt-3 inline-flex text-xs font-semibold text-[#183d32] underline underline-offset-4"
                  >
                    View restaurant profile →
                  </Link>
                </div>
              </Popup>
            </Marker>
          );
        })}
      </MapContainer>

      <div className="pointer-events-none absolute left-3 top-3 z-[500] rounded-lg border border-white/70 bg-[#f7f5ed]/95 px-3 py-2 shadow-sm backdrop-blur">
        <p className="text-[10px] font-semibold uppercase tracking-[.12em] text-[#183d32]">
          Hyderabad · Telangana
        </p>
        <p className="mt-0.5 text-xs text-[#5e6b64]">
          {validRestaurants.length} mapped branches
        </p>
      </div>
    </div>
  );
}