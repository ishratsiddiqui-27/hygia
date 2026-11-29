"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { loadReports, type LocalReport } from "@/lib/reports";

export function TrackReports() {
  const [reports, setReports] = useState<LocalReport[] | null>(null);

  useEffect(() => {
    setReports(loadReports());
  }, []);

  if (reports === null) return <p className="text-sm text-muted">Loading your reports…</p>;

  if (reports.length === 0)
    return (
      <div className="rounded-lg border border-line bg-white p-10 text-center">
        <p className="font-medium text-forest">You haven’t submitted any reports on this device.</p>
        <Button href="/report" className="mt-5">
          Report a concern
        </Button>
      </div>
    );

  return (
    <ul className="space-y-4">
      {reports.map((r) => (
        <li key={r.id} className="rounded-lg border border-line bg-white p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="font-serif text-lg text-forest">{r.restaurantName}</p>
            <div className="flex gap-2">
              <Badge tone="amber">{r.status}</Badge>
              <Badge tone="neutral">{r.verification}</Badge>
            </div>
          </div>
          <p className="mt-1 font-mono text-xs text-muted">
            {r.id} · submitted {new Date(r.createdAt).toLocaleDateString("en-IN")}
          </p>
          <p className="mt-3 text-sm text-ink">{r.description}</p>
          {r.suggestedCategory && (
            <p className="mt-2 text-xs text-muted">
              Suggested category (machine-assisted, not proof): {r.suggestedCategory}
            </p>
          )}
        </li>
      ))}
    </ul>
  );
}