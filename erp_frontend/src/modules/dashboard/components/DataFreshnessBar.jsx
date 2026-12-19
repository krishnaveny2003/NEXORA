import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { fetchEtlLastRun, triggerEtlRun } from "@/modules/dashboard/services/analyticsService";
import { Button } from "@/shared/components/ui/button";
import { cn } from "@/shared/utils/cn";
import { RefreshCw } from "lucide-react";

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
  const [refreshing, setRefreshing] = useState(false);
  const [message, setMessage] = useState(null);

  async function load() {
    try {
      const result = await fetchEtlLastRun();
      setData(result);
      setError(false);
    } catch {
      setError(true);
    }
  }

  useEffect(() => {
    let cancelled = false;
    async function tick() {
      try {
        const result = await fetchEtlLastRun();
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

  async function handleRefresh() {
    setRefreshing(true);
    setMessage(null);
    try {
      await triggerEtlRun({ sync: true });
      setMessage(t("dashboard.figuresUpdated", { defaultValue: "Figures updated." }));
      await load();
    } catch (err) {
      const status = err?.response?.status;
      if (status === 501 || status === 503) {
        setMessage(t("dashboard.updateUnavailable", { defaultValue: "Automatic update is not available right now." }));
      } else if (status === 409) {
        setMessage(t("dashboard.updateRunning", { defaultValue: "An update is already running — please wait." }));
      } else {
        setMessage(t("dashboard.updateFailed", { defaultValue: "Could not update figures. Try again shortly." }));
      }
    } finally {
      setRefreshing(false);
    }
  }

  const minutesAgo = data?.minutes_since_last_run ?? null;
  const level = error ? "offline" : freshnessLevel(minutesAgo);
  const timeStr = formatMinutes(minutesAgo, t);
  const label =
    level === "live"
      ? `${t("dashboard.figuresUpToDate")}${timeStr ? ` · ${timeStr}` : ""}`
      : level === "stale"
        ? `${t("dashboard.figuresStale")}${timeStr ? ` · ${timeStr}` : ""}`
        : t("dashboard.figuresUnavailable", { defaultValue: "Figures unavailable" });

  return (
    <div className="flex flex-col items-stretch gap-1 sm:items-end">
      <div className="flex flex-wrap items-center justify-end gap-2 text-xs text-muted-foreground">
        <span className={cn("h-2 w-2 shrink-0 rounded-full", DOT_CLASS[level])} aria-hidden />
        <span className="text-end">{label}</span>
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="h-8 gap-1.5 px-3 text-xs"
          disabled={refreshing}
          onClick={handleRefresh}
        >
          <RefreshCw className={cn("h-3.5 w-3.5", refreshing && "animate-spin")} />
          {refreshing ? t("common.loading") : t("dashboard.updateFigures")}
        </Button>
      </div>
      {message ? <p className="max-w-xs text-end text-[11px] leading-snug text-muted-foreground">{message}</p> : null}
    </div>
  );
}
