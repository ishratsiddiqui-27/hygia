import { clsx } from "clsx";

type Tone = "neutral" | "sage" | "amber" | "critical";

const tones: Record<Tone, string> = {
  neutral: "bg-white text-muted border border-line",
  sage: "bg-sage-100 text-forest",
  amber: "bg-amber-100 text-[#8a5f17]",
  // Red is reserved for CONFIRMED critical findings only.
  critical: "bg-critical text-white",
};

export function Badge({
  children,
  tone = "neutral",
  className,
}: {
  children: React.ReactNode;
  tone?: Tone;
  className?: string;
}) {
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-medium",
        tones[tone],
        className
      )}
    >
      {children}
    </span>
  );
}