import { ArrowRight, ClipboardCheck, FileSearch, MessageSquareWarning } from "lucide-react";
import { Container } from "@/components/ui/Container";
import { Button } from "@/components/ui/Button";
import { ImagePlaceholder } from "@/components/ui/ImagePlaceholder";
import { RestaurantCard } from "@/components/RestaurantCard";
import { getFeaturedRestaurants, getPlatformStats } from "@/lib/api";
import type { PlatformStats, Restaurant } from "@/lib/types";

export default async function LandingPage() {
  let restaurants: Restaurant[] = [];
  let stats: PlatformStats | null = null;
  let failed = false;

  try {
    [restaurants, stats] = await Promise.all([getFeaturedRestaurants(), getPlatformStats()]);
  } catch {
    failed = true;
  }

  const featured = restaurants[0];

  const statItems = stats
    ? [
        { value: stats.restaurantsListed.toLocaleString("en-IN"), label: "Restaurants listed" },
        { value: stats.inspectionRecords.toLocaleString("en-IN"), label: "Inspection records" },
        { value: stats.reportsUnderReview.toLocaleString("en-IN"), label: "Reports under review" },
        { value: stats.ownerResponses.toLocaleString("en-IN"), label: "Owner responses" },
      ]
    : [];

  return (
    <>
      {/* Hero */}
      <section>
        <Container className="grid gap-10 py-12 lg:grid-cols-2 lg:items-center lg:py-20">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-sage">
              Food-safety intelligence
            </p>
            <h1 className="mt-4 font-serif text-4xl leading-[1.1] text-forest sm:text-5xl lg:text-6xl">
              Know more.
              <br />
              Choose with confidence.
            </h1>
            <p className="mt-5 max-w-md text-base leading-relaxed text-muted">
              Explore available inspection information, understand what has been reported, and
              see how restaurants respond — all in one place.
            </p>
            <div className="mt-7 flex flex-wrap gap-3">
              <Button href="/restaurants" size="lg">
                Explore restaurants <ArrowRight className="h-4 w-4" />
              </Button>
              <Button href="/report" variant="secondary" size="lg">
                Report a concern
              </Button>
            </div>

            {stats && (
              <dl className="mt-10 grid grid-cols-2 gap-px overflow-hidden rounded-lg bg-forest-700 sm:grid-cols-4">
                {statItems.map((s) => (
                  <div key={s.label} className="bg-forest p-4">
                    <dt className="sr-only">{s.label}</dt>
                    <dd className="font-serif text-2xl text-white">{s.value}</dd>
                    <p className="mt-1 text-xs text-sage">{s.label}</p>
                  </div>
                ))}
              </dl>
            )}
          </div>

          <div className="relative">
            <ImagePlaceholder
              src={featured?.imageUrl}
              alt={featured?.name}
              className="h-80 w-full rounded-xl sm:h-[28rem]"
            />
            {featured && (
              <div className="absolute bottom-4 left-4 right-4 rounded-lg border border-line bg-white p-4 shadow-sm sm:left-auto sm:w-64">
                <p className="font-serif text-lg text-forest">{featured.name}</p>
                <p className="text-sm text-muted">
                  {featured.cuisine} · {featured.area}
                </p>
                <Button
                  href={`/restaurants/${featured.id}`}
                  variant="primary"
                  size="sm"
                  className="mt-3 w-full"
                >
                  View profile
                </Button>
              </div>
            )}
          </div>
        </Container>
      </section>

      {/* From scattered information to a clearer picture */}
      <section className="border-y border-line bg-white">
        <Container className="py-16">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-sage">
            How HYGIA works
          </p>
          <h2 className="mt-3 max-w-xl font-serif text-3xl text-forest sm:text-4xl">
            From scattered information to a clearer picture.
          </h2>
          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {[
              {
                icon: FileSearch,
                title: "See what is on record",
                text: "Restaurant profiles bring together available inspection history in one view.",
              },
              {
                icon: MessageSquareWarning,
                title: "Share what you observed",
                text: "Submit a concern with details and evidence. Reports start as Under Review.",
              },
              {
                icon: ClipboardCheck,
                title: "Reviewed, not assumed",
                text: "Authorities verify reports and owners can respond. Nothing is treated as proven automatically.",
              },
            ].map(({ icon: Icon, title, text }) => (
              <div key={title} className="rounded-lg border border-line bg-cream p-6">
                <Icon className="h-6 w-6 text-forest" aria-hidden />
                <h3 className="mt-4 font-serif text-xl text-forest">{title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted">{text}</p>
              </div>
            ))}
          </div>
        </Container>
      </section>

      {/* Featured restaurants */}
      <section>
        <Container className="py-16">
          <div className="flex items-end justify-between gap-4">
            <h2 className="font-serif text-3xl text-forest">Explore restaurants</h2>
            <Button href="/restaurants" variant="ghost" size="sm">
              View all <ArrowRight className="h-4 w-4" />
            </Button>
          </div>

          {failed ? (
            <div className="mt-8 rounded-lg border border-line bg-white p-8 text-center">
              <p className="font-medium text-forest">We couldn’t load restaurants right now.</p>
              <p className="mt-1 text-sm text-muted">Please try again in a moment.</p>
            </div>
          ) : restaurants.length === 0 ? (
            <div className="mt-8 rounded-lg border border-line bg-white p-8 text-center">
              <p className="font-medium text-forest">No restaurants to show yet.</p>
            </div>
          ) : (
            <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {restaurants.map((r) => (
                <RestaurantCard key={r.id} restaurant={r} />
              ))}
            </div>
          )}
        </Container>
      </section>

      {/* CTA */}
      <section className="pb-16">
        <Container>
          <div className="flex flex-col items-start justify-between gap-6 rounded-xl bg-sage-100 p-8 md:flex-row md:items-center">
            <div>
              <h2 className="font-serif text-2xl text-forest">
                Your experience can help build a clearer picture.
              </h2>
              <p className="mt-2 max-w-lg text-sm text-muted">
                Reports are reviewed before they are treated as verified.
              </p>
            </div>
            <Button href="/report" size="lg">
              Report a concern
            </Button>
          </div>
        </Container>
      </section>
    </>
  );
}