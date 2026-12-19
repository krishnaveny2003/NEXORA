import { useTranslation } from "react-i18next";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { Skeleton } from "@/shared/components/ui/skeleton";
import { EmptyDataNotice } from "@/modules/dashboard/components/EmptyDataNotice";
import { cn } from "@/shared/utils/cn";

/** Chart card shell with loading and empty states. */
export function ChartCard({
  title,
  description,
  action,
  loading,
  error,
  report,
  children,
  className,
  height = 300,
}) {
  const { t } = useTranslation();
  const empty = report && report.has_data === false;

  return (
    <Card className={cn("border-border/80 shadow-none", className)}>
      <CardHeader className="flex flex-row items-start justify-between gap-4 space-y-0 pb-3">
        <div className="min-w-0 space-y-1">
          <CardTitle className="text-base font-semibold">{title}</CardTitle>
          {description ? (
            <CardDescription className="text-sm leading-relaxed">{description}</CardDescription>
          ) : null}
        </div>
        {action}
      </CardHeader>
      <CardContent>
        {error ? (
          <p className="rounded-md bg-muted/50 px-3 py-6 text-center text-sm text-muted-foreground">
            {t("dashboard.chartError")}
          </p>
        ) : loading ? (
          <Skeleton className="w-full rounded-lg" style={{ height }} />
        ) : empty ? (
          <EmptyDataNotice message={report?.message} fallback={t("dashboard.chartEmpty")} />
        ) : (
          <div style={{ height }}>{children}</div>
        )}
      </CardContent>
    </Card>
  );
}
