import Link from "next/link";
import { Container } from "@/components/ui/Container";

const COLUMNS = [
  {
    title: "Explore",
    links: [
      { href: "/restaurants", label: "Discover restaurants" },
      { href: "/map", label: "Food-safety map" },
    ],
  },
  {
    title: "Take action",
    links: [
      { href: "/report", label: "Report a concern" },
      { href: "/track", label: "Track a report" },
    ],
  },
  {
    title: "HYGIA",
    links: [
      { href: "/about", label: "About" },
      { href: "/sign-in", label: "Sign in" },
    ],
  },
];

export function Footer() {
  return (
    <footer className="border-t border-line bg-cream">
      <Container className="grid gap-10 py-12 md:grid-cols-[1.5fr_repeat(3,1fr)]">
        <div>
          <p className="font-serif text-xl font-semibold tracking-[0.18em] text-forest">
            HYGIA
          </p>
          <p className="mt-3 max-w-xs text-sm leading-relaxed text-muted">
            Clarity is a public good. Information, not assumptions.
          </p>
        </div>
        {COLUMNS.map((col) => (
          <div key={col.title}>
            <p className="text-xs font-semibold uppercase tracking-wider text-forest">
              {col.title}
            </p>
            <ul className="mt-4 space-y-2.5">
              {col.links.map((l) => (
                <li key={l.href}>
                  <Link href={l.href} className="text-sm text-muted hover:text-forest">
                    {l.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </Container>
      <div className="border-t border-line">
        <Container className="py-5">
          <p className="text-xs leading-relaxed text-muted">
            Citizen reports are unverified until reviewed by an authority. Information shown
            on HYGIA reflects available records and is not a safety guarantee.
          </p>
        </Container>
      </div>
    </footer>
  );
}