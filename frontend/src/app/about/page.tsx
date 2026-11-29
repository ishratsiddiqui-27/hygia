import { Container } from "@/components/ui/Container";

export const metadata = { title: "About — HYGIA" };

export default function AboutPage() {
  return (
    <Container className="max-w-3xl py-12">
      <p className="text-xs font-semibold uppercase tracking-[0.16em] text-sage">About HYGIA</p>
      <h1 className="mt-3 font-serif text-4xl text-forest">Clarity is a public good.</h1>
      <p className="mt-4 text-muted">
        HYGIA brings available food-safety information together so people can see what is on
        record, share what they observed, and understand how it is reviewed.
      </p>
      <div className="mt-10 space-y-4">
        {[
          ["Information, not assumptions", "We show what is on record, with its verification status. We do not assign safety ratings."],
          ["Reviewed, not assumed", "Citizen reports start as Under Review and stay unverified until an authority reviews them."],
          ["Machine assistance is not proof", "A suggested category from our language model helps sort a report. It never decides whether a report is true."],
          ["Honest about uncertainty", "Records without an event-specific source are withheld. Locations are approximate, not exact premises."],
        ].map(([t, d]) => (
          <div key={t} className="rounded-lg border border-line bg-white p-5">
            <h2 className="font-serif text-xl text-forest">{t}</h2>
            <p className="mt-1 text-sm text-muted">{d}</p>
          </div>
        ))}
      </div>
    </Container>
  );
}