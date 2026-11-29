"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Menu, X } from "lucide-react";
import { clsx } from "clsx";
import { Container } from "@/components/ui/Container";
import { Button } from "@/components/ui/Button";

const LINKS = [
  { href: "/restaurants", label: "Discover" },
  { href: "/map", label: "Food-safety map" },
  { href: "/report", label: "Report a concern" },
  { href: "/track", label: "Track a report" },
  { href: "/about", label: "About" },
];

export function Navbar() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  const isActive = (href: string) =>
    pathname === href || pathname.startsWith(href + "/");

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-cream/95 backdrop-blur-sm">
      <Container className="flex h-16 items-center justify-between">
        <Link
          href="/"
          className="font-serif text-xl font-semibold tracking-[0.18em] text-forest"
          onClick={() => setOpen(false)}
        >
          HYGIA
        </Link>

        <nav aria-label="Main" className="hidden items-center gap-7 lg:flex">
          {LINKS.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className={clsx(
                "text-sm transition-colors hover:text-forest",
                isActive(l.href) ? "font-medium text-forest" : "text-muted"
              )}
            >
              {l.label}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <Link href="/sign-in" className="text-sm text-muted hover:text-forest">
            Sign in
          </Link>
          <Button href="/report" size="sm">
            Report a concern
          </Button>
        </div>

        <button
          type="button"
          aria-label={open ? "Close menu" : "Open menu"}
          aria-expanded={open}
          onClick={() => setOpen((v) => !v)}
          className="rounded-md p-2 text-forest hover:bg-sage-100 lg:hidden"
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </Container>

      {open && (
        <div className="border-t border-line bg-cream lg:hidden">
          <Container className="flex flex-col py-3">
            {LINKS.map((l) => (
              <Link
                key={l.href}
                href={l.href}
                onClick={() => setOpen(false)}
                className={clsx(
                  "rounded-md px-2 py-3 text-sm",
                  isActive(l.href) ? "bg-sage-100 font-medium text-forest" : "text-muted"
                )}
              >
                {l.label}
              </Link>
            ))}
            <Link
              href="/sign-in"
              onClick={() => setOpen(false)}
              className="px-2 py-3 text-sm text-muted"
            >
              Sign in
            </Link>
          </Container>
        </div>
      )}
    </header>
  );
}