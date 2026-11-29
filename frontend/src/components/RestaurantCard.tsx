import Link from "next/link";
import { Badge } from "@/components/ui/Badge";
import { ImagePlaceholder } from "@/components/ui/ImagePlaceholder";
import type { Restaurant } from "@/lib/types";

function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function RestaurantCard({ restaurant: r }: { restaurant: Restaurant }) {
  return (
    <Link
      href={`/restaurants/${r.id}`}
      className="group block overflow-hidden rounded-lg border border-line bg-white transition-shadow hover:shadow-md"
    >
      <ImagePlaceholder src={r.imageUrl} alt={r.name} className="h-40 w-full" />
      <div className="p-4">
        <h3 className="font-serif text-lg font-medium text-forest group-hover:underline">
          {r.name}
        </h3>
        <p className="mt-0.5 text-sm text-muted">
          {r.cuisine} · {r.area}
        </p>
        <p className="mt-3 text-xs text-muted">
          {r.lastInspectionDate
            ? `Last inspection on record: ${formatDate(r.lastInspectionDate)}`
            : "No inspection record available"}
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          {r.reportsUnderReview > 0 && (
            <Badge tone="amber">{r.reportsUnderReview} under review</Badge>
          )}
          {r.ownerHasResponded && <Badge tone="sage">Owner responded</Badge>}
        </div>
      </div>
    </Link>
  );
}