import Link from "next/link";
import { notFound } from "next/navigation";
import { ExternalLink, Info } from "lucide-react";
import { Container } from "@/components/ui/Container";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { getRestaurant, getRestaurants } from "@/lib/api";
import { formatEventDate, verificationTone } from "@/lib/format";

export async function generateStaticParams() {
  const all = await getRestaurants();
  return all.map((r) => ({ id: r.id }));
}

export default async function RestaurantProfilePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const r = await getRestaurant(id);
  if (!r) notFound();

  const findings = r.events.reduce((n, e) => n + e.issues.length, 0);

  return (
    <Container className="py-10">
      <Link href="/restaurants" className="text-sm text-muted hover:text-forest">
        &larr; All restaurants
      </Link>

      <div className="mt-4 flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <h1 className="font-serif text-4xl text-forest">{r.name}</h1>
          <p className="mt-1 text-muted">{[r.locality, r.city].filter(Boolean).join(", ")}</p>
        </div>
        <Button href={`/report?restaurant=${r.id}`} variant="secondary">
          Report a concern
        </Button>
      </div>

      <div className="mt-8 grid grid-cols-2 gap-4 md:grid-cols-3">
        {[
          { v: r.events.length, l: "Inspection records shown" },
          { v: findings, l: "Findings on record" },
          { v: r.events[0] ? formatEventDate(r.events[0].date) : "None", l: "Most recent record" },
        ].map((s) => (
          <div key={s.l} className="rounded-lg border border-line bg-white p-4">
            <p className="font-serif text-2xl text-forest">{s.v}</p>
            <p className="mt-1 text-xs text-muted">{s.l}</p>
          </div>
        ))}
      </div>

      {r.coordinatesApproximate && (
        <p className="mt-4 flex items-start gap-2 text-xs text-muted">
          <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
          Location is approximate (area level) and not the exact premises.
        </p>
      )}

      <h2 className="mt-12 font-serif text-2xl text-forest">Inspection history</h2>

      {r.events.length === 0 ? (
        <div className="mt-4 rounded-lg border border-line bg-white p-8">
          <p className="font-medium text-forest">No publishable inspection record yet.</p>
          <p className="mt-1 max-w-xl text-sm text-muted">
            Records that cannot be supported by an event-specific source are withheld rather than
            shown as verified. Absence of a record is not a statement about this restaurant.
          </p>
        </div>
      ) : (
        <ol className="mt-4 space-y-5">
          {r.events.map((e) => (
            <li key={e.key} className="rounded-lg border border-line bg-white p-5 md:p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="font-serif text-xl text-forest">{formatEventDate(e.date)}</p>
                  <p className="text-sm text-muted">
                    {[e.inspectionType, e.authority].filter(Boolean).join(" · ")}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {e.verification && <Badge tone={verificationTone(e.verification)}>{e.verification}</Badge>}
                  {e.hygieneStatus && <Badge tone="neutral">{e.hygieneStatus}</Badge>}
                </div>
              </div>

              {e.eligibility && e.eligibility !== "Eligible with source citation" && (
                <p className="mt-4 rounded-md bg-amber-100 px-3 py-2 text-sm text-[#8a5f17]">
                  {e.eligibility}
                </p>
              )}

              {e.violations && (
                <div className="mt-4">
                  <p className="text-xs font-semibold uppercase tracking-wider text-forest">
                    Reported findings
                  </p>
                  <p className="mt-1 text-sm leading-relaxed text-ink">{e.violations}</p>
                </div>
              )}
              {e.actionTaken && (
                <div className="mt-4">
                  <p className="text-xs font-semibold uppercase tracking-wider text-forest">
                    Action recorded
                  </p>
                  <p className="mt-1 text-sm leading-relaxed text-ink">{e.actionTaken}</p>
                </div>
              )}

              {e.issues.length > 0 && (
                <div className="mt-4 overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-line text-xs text-muted">
                        <th className="py-2 pr-4 font-medium">Category</th>
                        <th className="py-2 pr-4 font-medium">Detail</th>
                        <th className="py-2 font-medium">Severity</th>
                      </tr>
                    </thead>
                    <tbody>
                      {e.issues.map((i, idx) => (
                        <tr key={i.recordId ?? idx} className="border-b border-line last:border-0">
                          <td className="py-2 pr-4">{i.category ?? "Needs manual review"}</td>
                          <td className="py-2 pr-4 text-muted">{i.tag ?? "—"}</td>
                          <td className="py-2 text-muted">{i.severity ?? "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
                {e.sourceUrl ? (
                  <a
                    href={e.sourceUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-forest underline"
                  >
                    Source{e.sourceName ? `: ${e.sourceName}` : ""} <ExternalLink className="h-3 w-3" aria-hidden />
                  </a>
                ) : (
                  <span>No event-specific source link available</span>
                )}
                {e.sourceLinkQuality && <span>{e.sourceLinkQuality}</span>}
              </div>
            </li>
          ))}
        </ol>
      )}
    </Container>
  );
}