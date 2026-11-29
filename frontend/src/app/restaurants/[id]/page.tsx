
import Link from "next/link";
import { notFound } from "next/navigation";
import { Container } from "@/components/ui/Container";
import { Badge } from "@/components/ui/Badge";
import { getRestaurant, getRestaurants } from "@/lib/api";

export async function generateStaticParams() {
  const restaurants = await getRestaurants();
  return restaurants.map((restaurant) => ({ id: restaurant.id }));
}

export default async function RestaurantProfilePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const restaurant = await getRestaurant(id);

  if (!restaurant) notFound();

  const lastInspection = restaurant.lastInspectionDate
    ? new Intl.DateTimeFormat("en-IN", {
        day: "numeric",
        month: "long",
        year: "numeric",
      }).format(new Date(restaurant.lastInspectionDate))
    : "No record available";

  return (
    <Container className="py-10">
      <Link
        href="/restaurants"
        className="text-sm text-muted hover:text-forest"
      >
        &larr; All restaurants
      </Link>

      <div className="mt-6 flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <h1 className="font-serif text-4xl text-forest">
            {restaurant.name}
          </h1>
          <p className="mt-2 text-muted">
            {restaurant.cuisine} · {restaurant.area}
          </p>
        </div>

        <Link
          href={`/report?restaurant=${restaurant.id}`}
          className="inline-flex items-center justify-center rounded-md bg-forest px-5 py-3 text-sm font-medium text-white hover:opacity-90"
        >
          Report a concern
        </Link>
      </div>

      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div className="rounded-lg border border-line bg-white p-5">
          <p className="text-sm text-muted">Inspection records</p>
          <p className="mt-2 font-serif text-3xl text-forest">
            {restaurant.inspectionRecordCount}
          </p>
        </div>

        <div className="rounded-lg border border-line bg-white p-5">
          <p className="text-sm text-muted">Last inspection on record</p>
          <p className="mt-2 font-serif text-xl text-forest">
            {lastInspection}
          </p>
        </div>

        <div className="rounded-lg border border-line bg-white p-5">
          <p className="text-sm text-muted">Citizen reports under review</p>
          <p className="mt-2 font-serif text-3xl text-forest">
            {restaurant.reportsUnderReview}
          </p>
        </div>
      </div>

      <section className="mt-10 rounded-lg border border-line bg-white p-6">
        <h2 className="font-serif text-2xl text-forest">
          Public information
        </h2>

        <p className="mt-3 text-sm leading-relaxed text-muted">
          HYGIA displays available restaurant information and inspection
          record summaries. The number of records shown is not a safety
          rating or certification.
        </p>

        <div className="mt-5 flex flex-wrap gap-2">
          {restaurant.inspectionRecordCount > 0 ? (
            <Badge tone="sage">Inspection records available</Badge>
          ) : (
            <Badge tone="neutral">
              No inspection records available
            </Badge>
          )}

          {restaurant.reportsUnderReview > 0 && (
            <Badge tone="amber">
              {restaurant.reportsUnderReview} reports under review
            </Badge>
          )}

          {restaurant.ownerHasResponded && (
            <Badge tone="sage">Owner responded</Badge>
          )}
        </div>

        <p className="mt-5 text-xs text-muted">
          Citizen reports under review are not verified inspection findings.
        </p>
      </section>
    </Container>
  );
}
