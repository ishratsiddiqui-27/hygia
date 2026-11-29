import Image from "next/image";
import { UtensilsCrossed } from "lucide-react";
import { clsx } from "clsx";

/** Flat placeholder. Pass `src` (e.g. "/images/olive-table.jpg") once you export Figma photos. */
export function ImagePlaceholder({
  src,
  alt = "",
  className,
}: {
  src?: string;
  alt?: string;
  className?: string;
}) {
  return (
    <div
      className={clsx(
        "relative flex items-center justify-center overflow-hidden bg-sage-100",
        className
      )}
    >
      {src ? (
        <Image src={src} alt={alt} fill className="object-cover" sizes="(min-width:1024px) 40vw, 100vw" />
      ) : (
        <UtensilsCrossed className="h-8 w-8 text-sage" aria-hidden />
      )}
    </div>
  );
}