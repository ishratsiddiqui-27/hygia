export function formatEventDate(date: string | null | undefined): string {
  if (!date) return "Date unavailable";

  const parsed = new Date(date);
  if (Number.isNaN(parsed.getTime())) return date;

  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(parsed);
}

export function verificationTone(
  verification: string
): "neutral" | "sage" | "amber" | "critical" {
  const value = verification.toLowerCase();

  if (value.includes("verified") && !value.includes("unverified")) {
    return "sage";
  }

  if (
    value.includes("review") ||
    value.includes("pending") ||
    value.includes("unverified")
  ) {
    return "amber";
  }

  return "neutral";
}
