
import { Suspense } from "react";
import { Container } from "@/components/ui/Container";
import { ReportForm } from "@/components/ReportForm";
import { getRestaurants } from "@/lib/api";

export const metadata = { title: "Report a concern — HYGIA" };

async function FormLoader({
  searchParams,
}: {
  searchParams: Promise<{ restaurant?: string }>;
}) {
  const [restaurants, sp] = await Promise.all([
    getRestaurants(),
    searchParams,
  ]);

  const options = restaurants.map((r) => ({
    id: r.id,
    name: r.name,
    locality: r.area,
  }));

  return <ReportForm restaurants={options} initialId={sp.restaurant} />;
}

export default function ReportPage({
  searchParams,
}: {
  searchParams: Promise<{ restaurant?: string }>;
}) {
  return (
    <Container className="max-w-3xl py-12">
      <h1 className="font-serif text-4xl text-forest">
        A concern worth understanding.
      </h1>

      <p className="mt-3 text-muted">
        Tell us what you observed. Reports are reviewed before they are
        treated as verified.
      </p>

      <div className="mt-8">
        <Suspense
          fallback={<p className="text-sm text-muted">Loading form…</p>}
        >
          <FormLoader searchParams={searchParams} />
        </Suspense>
      </div>
    </Container>
  );
}
