import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { fetchDataFreshness } from "@/modules/dashboard/services/analyticsService";
import { cn } from "@/shared/utils/cn";

function freshnessLevel(minutesAgo) {
  if (minutesAgo == null) return "offline";
  if (minutesAgo < 90) return "live";
  if (minutesAgo < 360) return "stale";
  return "offline";
}

function formatMinutes(minutes, t) {
  if (minutes == null) return null;
  if (minutes < 1) return t("dashboard.justNow", { defaultValue: "just now" });
  if (minutes < 60) return t("dashboard.minAgo", { count: Math.round(minutes), defaultValue: "{{count}} min ago" });
  const h = Math.floor(minutes / 60);
  const m = Math.round(minutes % 60);
  return m > 0
    ? t("dashboard.hoursMinAgo", { h, m, defaultValue: "{{h}}h {{m}}min ago" })
    : t("dashboard.hoursAgo", { h, defaultValue: "{{h}}h ago" });
}

const DOT_CLASS = {
  live: "bg-emerald-500",
  stale: "bg-amber-400",
  offline: "bg-rose-500",
};

export function DataFreshnessBar() {
  const { t } = useTranslation();
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function tick() {
      try {
        const result = await fetchDataFreshness();
        if (!cancelled) {
          setData(result);
          setError(false);
        }
      } catch {
        if (!cancelled) setError(true);
      }
    }
    tick();
    const interval = setInterval(tick, 60_000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  const minutesAgo = data?.minutes_since_last_run ?? null;
  const level = error ? "offline" : freshnessLevel(minutesAgo);
  const timeStr = formatMinutes(minutesAgo, t);
  const label =
    level === "live"
      ? `${t("dashboard.figuresUpToDate")}${timeStr ? ` · ${timeStr}` : ""}`
      : level === "stale"
        ? `${t("dashboard.figuresStale")}${timeStr ? ` · ${timeStr}` : ""}`
        : t("dashboard.figuresUnavailable", { defaultValue: "MongoDB source data unavailable" });

  return (
    <div className="flex items-center justify-end gap-2 text-xs text-muted-foreground">
      <span className={cn("h-2 w-2 shrink-0 rounded-full", DOT_CLASS[level])} aria-hidden />
      <span className="text-end">{label}</span>
    </div>
  );
}
