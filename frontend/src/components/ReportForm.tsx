"use client";

import Link from "next/link";
import { useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { classifyComplaint, saveReport, type LocalReport } from "@/lib/reports";

interface Option {
  id: string;
  name: string;
  locality: string | null;
}

export function ReportForm({ restaurants, initialId }: { restaurants: Option[]; initialId?: string }) {
  const [restaurantId, setRestaurantId] = useState(
    restaurants.some((r) => r.id === initialId) ? (initialId as string) : ""
  );
  const [description, setDescription] = useState("");
  const [observedOn, setObservedOn] = useState("");
  const [fileName, setFileName] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<LocalReport | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!restaurantId) return setError("Please choose a restaurant.");
    if (description.trim().length < 20)
      return setError("Please describe what you observed in at least 20 characters.");

    setSubmitting(true);
    const restaurant = restaurants.find((r) => r.id === restaurantId)!;
    const suggestion = await classifyComplaint(description.trim());
    const saved = saveReport({
      restaurantId,
      restaurantName: restaurant.name,
      description: description.trim(),
      observedOn: observedOn || null,
      evidenceFileName: fileName,
      suggestedCategory: suggestion?.category ?? null,
      suggestedConfidence: suggestion?.confidence ?? null,
    });
    setSubmitting(false);
    setDone(saved);
  }

  if (done) {
    return (
      <div className="rounded-lg border border-line bg-white p-8">
        <CheckCircle2 className="h-8 w-8 text-forest" aria-hidden />
        <h2 className="mt-4 font-serif text-3xl text-forest">Your concern has been received.</h2>
        <p className="mt-2 max-w-xl text-sm text-muted">
          Reference <span className="font-mono text-ink">{done.id}</span>. Status:{" "}
          <strong className="text-ink">Under Review &middot; Unverified</strong>. A report is not
          treated as verified until an authority reviews it.
        </p>
        {done.suggestedCategory && (
          <p className="mt-3 max-w-xl rounded-md bg-sage-100 px-3 py-2 text-sm text-forest">
            Suggested category (machine-assisted, not proof): {done.suggestedCategory}
          </p>
        )}
        <p className="mt-3 max-w-xl text-xs text-muted">
          Demo mode: this report is saved on this device only, because the backend is not connected yet.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Button href="/track">Track this report</Button>
          <Button href="/restaurants" variant="secondary">
            Back to restaurants
          </Button>
        </div>
      </div>
    );
  }

  const field = "w-full rounded-md border border-line bg-white px-3 py-2.5 text-sm text-ink";

  return (
    <form onSubmit={onSubmit} className="space-y-5 rounded-lg border border-line bg-white p-6" noValidate>
      <div>
        <label htmlFor="restaurant" className="mb-1 block text-sm font-medium text-forest">
          Restaurant
        </label>
        <select
          id="restaurant"
          value={restaurantId}
          onChange={(e) => setRestaurantId(e.target.value)}
          className={`${field} h-11`}
        >
          <option value="">Choose a restaurant</option>
          {restaurants.map((r) => (
            <option key={r.id} value={r.id}>
              {r.name}
              {r.locality ? ` — ${r.locality}` : ""}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label htmlFor="description" className="mb-1 block text-sm font-medium text-forest">
          What did you observe?
        </label>
        <textarea
          id="description"
          rows={5}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Describe what you saw, where, and when. Stick to what you observed."
          className={field}
        />
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label htmlFor="date" className="mb-1 block text-sm font-medium text-forest">
            Date observed (optional)
          </label>
          <input
            id="date"
            type="date"
            value={observedOn}
            onChange={(e) => setObservedOn(e.target.value)}
            className={`${field} h-11`}
          />
        </div>
        <div>
          <label htmlFor="evidence" className="mb-1 block text-sm font-medium text-forest">
            Evidence (optional)
          </label>
          <input
            id="evidence"
            type="file"
            accept="image/*,application/pdf"
            onChange={(e) => setFileName(e.target.files?.[0]?.name ?? null)}
            className="block w-full text-sm text-muted file:mr-3 file:rounded-md file:border-0 file:bg-sage-100 file:px-3 file:py-2.5 file:text-sm file:text-forest"
          />
        </div>
      </div>

      <p className="text-xs text-muted">
        Your report starts as <strong>Under Review / Unverified</strong>. Any suggested category
        is machine assistance only and is not proof.
      </p>

      {error && (
        <p role="alert" className="rounded-md bg-amber-100 px-3 py-2 text-sm text-[#8a5f17]">
          {error}
        </p>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <Button type="submit" disabled={submitting}>
          {submitting ? "Submitting…" : "Submit concern"}
        </Button>
        <Link href="/restaurants" className="text-sm text-muted hover:text-forest">
          Cancel
        </Link>
      </div>
    </form>
  );
}