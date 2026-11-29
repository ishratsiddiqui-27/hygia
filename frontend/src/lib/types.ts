export interface Restaurant {
  id: string;
  name: string;
  cuisine: string;
  area: string;
  /** ISO date of the last inspection ON RECORD, or null if none is available. */
  lastInspectionDate: string | null;
  inspectionRecordCount: number;
  /** Citizen reports that are still Under Review / Unverified. */
  reportsUnderReview: number;
  ownerHasResponded: boolean;
  imageUrl?: string;
}

export interface PlatformStats {
  restaurantsListed: number;
  inspectionRecords: number;
  reportsUnderReview: number;
  ownerResponses: number;
}