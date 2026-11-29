// ⚠️ MOCK DATA — fictional restaurants and numbers for UI development only.
// Replace with real API responses (see src/lib/api.ts).
import type { PlatformStats, Restaurant } from "./types";

export const MOCK_RESTAURANTS: Restaurant[] = [
  {
    id: "olive-table",
    name: "The Olive Table",
    cuisine: "Mediterranean",
    area: "Banjara Hills",
    lastInspectionDate: "2026-09-12",
    inspectionRecordCount: 4,
    reportsUnderReview: 1,
    ownerHasResponded: true,
  },
  {
    id: "lakeside-kitchen",
    name: "Lakeside Kitchen",
    cuisine: "Continental",
    area: "Jubilee Hills",
    lastInspectionDate: "2026-08-03",
    inspectionRecordCount: 3,
    reportsUnderReview: 0,
    ownerHasResponded: false,
  },
  {
    id: "saffron-lane",
    name: "Saffron Lane",
    cuisine: "North Indian",
    area: "Madhapur",
    lastInspectionDate: "2026-10-01",
    inspectionRecordCount: 6,
    reportsUnderReview: 2,
    ownerHasResponded: true,
  },
  {
    id: "harbour-grill",
    name: "Harbour Grill",
    cuisine: "Seafood",
    area: "Gachibowli",
    lastInspectionDate: null,
    inspectionRecordCount: 0,
    reportsUnderReview: 0,
    ownerHasResponded: false,
  },
  {
    id: "green-fork",
    name: "The Green Fork",
    cuisine: "Vegetarian",
    area: "Kondapur",
    lastInspectionDate: "2026-07-21",
    inspectionRecordCount: 2,
    reportsUnderReview: 0,
    ownerHasResponded: false,
  },
  {
    id: "spice-route",
    name: "Spice Route",
    cuisine: "South Indian",
    area: "Secunderabad",
    lastInspectionDate: "2026-09-28",
    inspectionRecordCount: 5,
    reportsUnderReview: 1,
    ownerHasResponded: true,
  },
];

export const MOCK_STATS: PlatformStats = {
  restaurantsListed: 1248,
  inspectionRecords: 862,
  reportsUnderReview: 146,
  ownerResponses: 92,
};