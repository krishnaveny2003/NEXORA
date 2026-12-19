import { AlertTriangle, Boxes, Clock, Layers, ShieldCheck } from "lucide-react";
import { ChartCard } from "@/modules/dashboard/components/ChartCard";
import { KpiStatCard } from "@/modules/dashboard/components/KpiStatCard";
import { SectionHeader } from "@/modules/dashboard/components/SectionHeader";
import { AnalyticsBarChart } from "@/modules/dashboard/components/charts/AnalyticsBarChart";
import { AnalyticsPieChart } from "@/modules/dashboard/components/charts/AnalyticsPieChart";
import { useAnalyticsReport } from "@/modules/dashboard/hooks/useAnalyticsReport";
import {
  fetchInventoryByStatus,
  fetchInventoryCoverage,
  fetchInventoryExpiryRisk,
  fetchInventoryFillRate,
  fetchInventoryStockByMaterial,
  fetchInventorySummary,
  fetchReorderAlerts,
} from "@/modules/dashboard/services/analyticsService";
import { formatPercent } from "@/modules/dashboard/utils/formatKpi";
import { Badge } from "@/shared/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { formatNumber, shortId } from "@/shared/utils/format";

const LEVEL_LABEL = {
  critical: "Urgent",
  warning: "Soon",
  ok: "OK",
  no_consumption_data: "Unknown",
};

const LEVEL_VARIANT = {
  critical: "destructive",
  warning: "secondary",
  ok: "outline",
  no_consumption_data: "outline",
};

/** Stock summary in plain business language. */
export function InventoryAnalyticsSection() {
  const summary = useAnalyticsReport(fetchInventorySummary, []);
  const byStatus = useAnalyticsReport(fetchInventoryByStatus, []);
  const byMaterial = useAnalyticsReport(() => fetchInventoryStockByMaterial(12), []);
  const reorder = useAnalyticsReport(() => fetchReorderAlerts(), []);
  const coverage = useAnalyticsReport(fetchInventoryCoverage, []);
  const fillRate = useAnalyticsReport(fetchInventoryFillRate, []);
  const expiry = useAnalyticsReport(fetchInventoryExpiryRisk, []);

  const kpis = summary.data;
  const cov = coverage.data;
  const fill = fillRate.data;
  const exp = expiry.data;
  const alerts = (reorder.data?.alerts ?? []).filter((a) =>
    ["critical", "warning"].includes(a.alert_level)
  );

  return (
    <div className="space-y-8">
      <SectionHeader
        title="Stock"
        subtitle="How long supplies will last, how complete deliveries are, and what needs attention soon."
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiStatCard
          label="Days of stock left"
          value={cov?.median_days_cover == null ? "—" : formatNumber(cov.median_days_cover)}
          hint={
            cov?.implied_annual_turns != null
              ? `Stock turns over about ${formatNumber(cov.implied_annual_turns)} times a year`
              : "Typical days until materials run low"
          }
          icon={Clock}
          loading={coverage.loading}
        />
        <KpiStatCard
          label="Deliveries accepted"
          value={formatPercent(fill?.fill_rate_pct)}
          hint="Share of ordered quantity that was accepted into stock"
          icon={ShieldCheck}
          loading={fillRate.loading}
        />
        <KpiStatCard
          label="Expiring within a month"
          value={formatNumber(exp?.qty_30d)}
          hint={`${formatNumber(exp?.lots_30d)} lots · this week: ${formatNumber(exp?.qty_7d)}`}
          icon={AlertTriangle}
          loading={expiry.loading}
        />
        <KpiStatCard
          label="Need reorder soon"
          value={formatNumber(reorder.data?.critical_count)}
          hint={`${formatNumber(reorder.data?.warning_count)} more to watch`}
          loading={reorder.loading}
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <KpiStatCard
          label="Stock lots"
          value={formatNumber(kpis?.stock_lot_count)}
          icon={Layers}
          loading={summary.loading}
        />
        <KpiStatCard
          label="Total quantity"
          value={formatNumber(kpis?.total_quantity)}
          icon={Boxes}
          loading={summary.loading}
        />
        <KpiStatCard
          label="Waiting for check"
          value={formatNumber(kpis?.pending_notifications)}
          hint="Deliveries still to approve or reject"
          loading={summary.loading}
        />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <ChartCard
          title="Stock by condition"
          description="How much is ready to use, on hold, or already used up."
          loading={byStatus.loading}
          error={byStatus.error}
          report={byStatus.data}
        >
          <AnalyticsPieChart
            points={byStatus.data?.points}
            valueFormatter={(v) => formatNumber(v)}
          />
        </ChartCard>

        <ChartCard
          title="Stock by material"
          description="Which materials you have the most of."
          loading={byMaterial.loading}
          error={byMaterial.error}
          report={byMaterial.data}
        >
          <AnalyticsBarChart
            points={byMaterial.data?.points}
            layout="vertical"
            valueFormatter={(v) => formatNumber(v)}
          />
        </ChartCard>
      </div>

      <Card className="border-border/80 shadow-none">
        <CardHeader className="pb-2">
          <CardTitle className="text-base font-semibold">Running low</CardTitle>
          <CardDescription className="leading-relaxed">
            Materials that may run out within about two weeks at the current usage rate.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {reorder.loading ? (
            <p className="text-sm text-muted-foreground">Loading…</p>
          ) : reorder.error ? (
            <p className="text-sm text-muted-foreground">This list could not be loaded.</p>
          ) : alerts.length === 0 ? (
            <p className="text-sm text-muted-foreground">Nothing urgent — stock looks fine for now.</p>
          ) : (
            <ul className="space-y-2">
              {alerts.slice(0, 8).map((a) => (
                <li
                  key={a.raw_material_id || a.raw_material_name}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border/70 px-3 py-2.5 text-sm"
                >
                  <div>
                    <div className="font-medium">
                      {a.raw_material_name || shortId(a.raw_material_id)}
                    </div>
                    <div className="text-muted-foreground">
                      On hand {formatNumber(a.total_on_hand)}
                      {a.days_until_stockout == null
                        ? " · usage rate unknown"
                        : ` · about ${formatNumber(a.days_until_stockout)} days left`}
                    </div>
                  </div>
                  <Badge variant={LEVEL_VARIANT[a.alert_level] || "outline"}>
                    {LEVEL_LABEL[a.alert_level] || a.alert_level}
                  </Badge>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
