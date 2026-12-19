import { cn } from "@/shared/utils/cn";

/** Circular avatar with image or fallback initials. */
export function Avatar({ src, alt, initials, className, imageClassName }) {
  return (
    <div
      className={cn(
        "relative flex h-24 w-24 shrink-0 items-center justify-center overflow-hidden rounded-full border-2 border-border bg-muted",
        className
      )}
    >
      {src ? (
        <img src={src} alt={alt || "Profile"} className={cn("h-full w-full object-cover", imageClassName)} />
      ) : (
        <span className="text-2xl font-semibold text-muted-foreground">{initials}</span>
      )}
    </div>
  );
}
