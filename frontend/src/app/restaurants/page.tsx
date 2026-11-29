import { Container } from "@/components/ui/Container";
import { RestaurantExplorer } from "@/components/RestaurantExplorer";
import { getRestaurants } from "@/lib/api";

export const metadata = { title: "Discover restaurants — HYGIA" };

export default async function RestaurantsPage() {
  const restaurants = await getRestaurants();
  return (
    <Container className="py-12">
      <h1 className="font-serif text-4xl text-forest">A little more clarity. A better-informed choice.</h1>
      <p className="mt-3 max-w-2xl text-muted">
        Browse restaurant branches and the inspection information available for them. Each record
        shows its verification status. This is not a safety rating.
      </p>
      <div className="mt-8">
        <RestaurantExplorer restaurants={restaurants} />
      </div>
    </Container>
  );
}