import { useState } from "react";
import { DollarSign, Package, ShoppingBag, TrendingUp } from "lucide-react";
import { ChartCard } from "@/modules/dashboard/components/ChartCard";
import { GranularitySelect } from "@/modules/dashboard/components/GranularitySelect";
import { KpiStatCard } from "@/modules/dashboard/components/KpiStatCard";
import { SectionHeader } from "@/modules/dashboard/components/SectionHeader";
import { AnalyticsBarChart } from "@/modules/dashboard/components/charts/AnalyticsBarChart";
import { AnalyticsLineChart } from "@/modules/dashboard/components/charts/AnalyticsLineChart";
import { useAnalyticsReport } from "@/modules/dashboard/hooks/useAnalyticsReport";
import {
  fetchSalesAovTrend,
  fetchSalesGrowth,
  fetchSalesProductConcentration,
  fetchSalesRevenueTrend,
  fetchSalesSummary,
  fetchSalesTopProducts,
} from "@/modules/dashboard/services/analyticsService";
import { focusRiskLabel, formatPercent } from "@/modules/dashboard/utils/formatKpi";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { formatCurrency, formatNumber } from "@/shared/utils/format";

/** Sales summary in plain business language. */
export function SalesAnalyticsSection() {
  const [granularity, setGranularity] = useState("month");

  const summary = useAnalyticsReport(fetchSalesSummary, []);
  const revenueTrend = useAnalyticsReport(
    () => fetchSalesRevenueTrend(granularity),
    [granularity]
  );
  const aovTrend = useAnalyticsReport(() => fetchSalesAovTrend(granularity), [granularity]);
  const growth = useAnalyticsReport(() => fetchSalesGrowth(granularity), [granularity]);
  const concentration = useAnalyticsReport(fetchSalesProductConcentration, []);
  const topProducts = useAnalyticsReport(() => fetchSalesTopProducts(10), []);

  const kpis = summary.data;
  const conc = concentration.data;
  const focus = focusRiskLabel(conc?.top3_share);

  return (
    <div className="space-y-8">
      <SectionHeader
        title="Sales"
        subtitle="How much you sell, how big a typical order is, and whether a few products carry most of the revenue."
        action={<GranularitySelect value={granularity} onChange={setGranularity} />}
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiStatCard
          label="Total sales"
          value={formatCurrency(kpis?.total_revenue)}
          delta={growth.data?.mom_pct}
          deltaLabel="vs last period"
          icon={DollarSign}
          loading={summary.loading || growth.loading}
        />
        <KpiStatCard
          label="Typical order size"
          value={formatCurrency(kpis?.avg_order_value)}
          hint="Average amount per sale"
          icon={TrendingUp}
          loading={summary.loading}
        />
        <KpiStatCard
          label="Top products share"
          value={formatPercent(conc?.top3_share)}
          hint={focus.detail}
          icon={Package}
          loading={concentration.loading}
        />
        <KpiStatCard
          label="Number of sales"
          value={formatNumber(kpis?.sale_count)}
          hint={
            growth.data?.yoy_pct != null
              ? `${formatPercent(growth.data.yoy_pct, { signed: true })} vs last year`
              : focus.title
          }
          icon={ShoppingBag}
          loading={summary.loading}
        />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <ChartCard
          title="Sales over time"
          description="How sales income changes from period to period."
          loading={revenueTrend.loading}
          error={revenueTrend.error}
          report={revenueTrend.data}
        >
          <AnalyticsLineChart points={revenueTrend.data?.points} />
        </ChartCard>

        <ChartCard
          title="Typical order size over time"
          description="Whether customers are buying larger or smaller orders."
          loading={aovTrend.loading}
          error={aovTrend.error}
          report={aovTrend.data}
        >
          <AnalyticsLineChart points={aovTrend.data?.points} />
        </ChartCard>
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <ChartCard
          title="Best-selling products"
          description="Products that bring in the most money."
          loading={topProducts.loading}
          error={topProducts.error}
          report={topProducts.data}
        >
          <AnalyticsBarChart points={topProducts.data?.points} layout="vertical" />
        </ChartCard>

        <Card className="border-border/80 shadow-none">
          <CardHeader className="pb-2">
            <CardTitle className="text-base font-semibold">Where sales come from</CardTitle>
            <CardDescription className="leading-relaxed">
              Share of sales by product. If a few products dominate, changes to those items matter most.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {concentration.loading ? (
              <p className="text-sm text-muted-foreground">Loading…</p>
            ) : !(conc?.top?.length) ? (
              <p className="text-sm text-muted-foreground">No product sales to show yet.</p>
            ) : (
              <ul className="space-y-2">
                {conc.top.slice(0, 6).map((row) => (
                  <li
                    key={row.label}
                    className="flex items-center justify-between gap-3 rounded-lg border border-border/70 px-3 py-2.5 text-sm"
                  >
                    <span className="truncate font-medium">{row.label}</span>
                    <span className="shrink-0 tabular-nums text-muted-foreground">
                      {formatCurrency(row.value)}
                      <span className="ml-2 text-foreground">{formatPercent(row.share_pct)}</span>
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
