import { Skeleton } from "@/shared/components/ui/skeleton";

/** Soft loading placeholder for module pages and panels. */
export function Loader({ label = "Loading…" }) {
  return (
    <div className="flex flex-col gap-4 py-10" role="status" aria-live="polite">
      <div className="space-y-2">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-4 w-72 max-w-full" />
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        <Skeleton className="h-24 rounded-lg" />
        <Skeleton className="h-24 rounded-lg" />
        <Skeleton className="h-24 rounded-lg" />
      </div>
      <Skeleton className="h-48 w-full rounded-lg" />
      <span className="sr-only">{label}</span>
    </div>
  );
}
