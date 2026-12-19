import { Card, CardContent, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { Skeleton } from "@/shared/components/ui/skeleton";
import { cn } from "@/shared/utils/cn";

/** KPI stat tile — plain labels, gentle change indicator. */
export function KpiStatCard({ label, value, hint, delta, deltaLabel = "vs last period", icon: Icon, loading, className }) {
  const deltaNum = delta == null || Number.isNaN(Number(delta)) ? null : Number(delta);
  const deltaPositive = deltaNum != null && deltaNum > 0;
  const deltaNegative = deltaNum != null && deltaNum < 0;

  return (
    <Card className={cn("border-border/80 shadow-none transition-colors hover:border-border", className)}>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">{label}</CardTitle>
        {Icon ? <Icon className="h-4 w-4 text-muted-foreground/80" aria-hidden /> : null}
      </CardHeader>
      <CardContent>
        {loading ? (
          <Skeleton className="h-8 w-24" />
        ) : (
          <>
            <div className="text-2xl font-semibold tracking-tight tabular-nums text-foreground">
              {value ?? "—"}
            </div>
            {deltaNum != null ? (
              <p
                className={cn(
                  "mt-1.5 text-xs leading-snug",
                  deltaPositive && "text-emerald-700",
                  deltaNegative && "text-rose-700",
                  !deltaPositive && !deltaNegative && "text-muted-foreground"
                )}
              >
                <span className="font-medium">
                  {deltaPositive ? "+" : ""}
                  {deltaNum.toFixed(1)}%
                </span>
                <span className="text-muted-foreground"> {deltaLabel}</span>
              </p>
            ) : hint ? (
              <p className="mt-1.5 text-xs leading-snug text-muted-foreground">{hint}</p>
            ) : null}
          </>
        )}
      </CardContent>
    </Card>
  );
}
