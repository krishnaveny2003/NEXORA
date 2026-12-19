import { useState } from "react";
import { DollarSign, PieChart, TrendingUp, Truck } from "lucide-react";
import { ChartCard } from "@/modules/dashboard/components/ChartCard";
import { GranularitySelect } from "@/modules/dashboard/components/GranularitySelect";
import { KpiStatCard } from "@/modules/dashboard/components/KpiStatCard";
import { SectionHeader } from "@/modules/dashboard/components/SectionHeader";
import { AnalyticsBarChart } from "@/modules/dashboard/components/charts/AnalyticsBarChart";
import { AnalyticsLineChart } from "@/modules/dashboard/components/charts/AnalyticsLineChart";
import { AnalyticsPieChart } from "@/modules/dashboard/components/charts/AnalyticsPieChart";
import { useAnalyticsReport } from "@/modules/dashboard/hooks/useAnalyticsReport";
import {
  fetchCostDrift,
  fetchPurchaseByStatus,
  fetchPurchaseGrowth,
  fetchPurchaseProviderConcentration,
  fetchPurchaseSpendTrend,
  fetchPurchaseSummary,
  fetchPurchaseTopMaterials,
  fetchPurchaseTopProviders,
} from "@/modules/dashboard/services/analyticsService";
import { focusRiskLabel, formatPercent } from "@/modules/dashboard/utils/formatKpi";
import { Badge } from "@/shared/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { formatCurrency, formatNumber, shortId } from "@/shared/utils/format";

/** Purchasing summary in plain business language. */
export function PurchaseAnalyticsSection() {
  const [granularity, setGranularity] = useState("month");

  const summary = useAnalyticsReport(fetchPurchaseSummary, []);
  const spendTrend = useAnalyticsReport(
    () => fetchPurchaseSpendTrend(granularity),
    [granularity]
  );
  const growth = useAnalyticsReport(() => fetchPurchaseGrowth(granularity), [granularity]);
  const concentration = useAnalyticsReport(fetchPurchaseProviderConcentration, []);
  const byStatus = useAnalyticsReport(fetchPurchaseByStatus, []);
  const topProviders = useAnalyticsReport(() => fetchPurchaseTopProviders(8), []);
  const topMaterials = useAnalyticsReport(() => fetchPurchaseTopMaterials(8), []);
  const costDrift = useAnalyticsReport(() => fetchCostDrift(10), []);

  const kpis = summary.data;
  const conc = concentration.data;
  const focus = focusRiskLabel(conc?.top3_share);
  const drifted = costDrift.data?.drifted ?? [];

  return (
    <div className="space-y-8">
      <SectionHeader
        title="Purchasing"
        subtitle="What you spend on materials, who you buy from, and where prices are moving."
        action={<GranularitySelect value={granularity} onChange={setGranularity} />}
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiStatCard
          label="Total spent"
          value={formatCurrency(kpis?.total_spend)}
          delta={growth.data?.mom_pct}
          deltaLabel="vs last period"
          icon={DollarSign}
          loading={summary.loading || growth.loading}
        />
        <KpiStatCard
          label="Top suppliers share"
          value={formatPercent(conc?.top3_share)}
          hint={focus.detail}
          icon={PieChart}
          loading={concentration.loading}
        />
        <KpiStatCard
          label="Average price per unit"
          value={formatCurrency(kpis?.avg_unit_price)}
          icon={Truck}
          loading={summary.loading}
        />
        <KpiStatCard
          label="Prices that jumped"
          value={formatNumber(drifted.length)}
          icon={TrendingUp}
          hint="Items that rose or fell more than 10%"
          loading={costDrift.loading}
        />
      </div>

      <ChartCard
        title="Spending over time"
        description="How much was spent on purchases in each period."
        loading={spendTrend.loading}
        error={spendTrend.error}
        report={spendTrend.data}
      >
        <AnalyticsLineChart points={spendTrend.data?.points} />
      </ChartCard>

      <div className="grid gap-4 xl:grid-cols-3">
        <ChartCard
          title="Orders by status"
          description="Where purchase orders stand today."
          loading={byStatus.loading}
          error={byStatus.error}
          report={byStatus.data}
          height={280}
        >
          <AnalyticsPieChart points={byStatus.data?.points} />
        </ChartCard>

        <ChartCard
          title="Top suppliers"
          description="Who you spend the most with."
          loading={topProviders.loading}
          error={topProviders.error}
          report={topProviders.data}
          height={280}
        >
          <AnalyticsBarChart points={topProviders.data?.points} layout="vertical" />
        </ChartCard>

        <ChartCard
          title="Top materials"
          description="Which materials cost the most overall."
          loading={topMaterials.loading}
          error={topMaterials.error}
          report={topMaterials.data}
          height={280}
        >
          <AnalyticsBarChart points={topMaterials.data?.points} layout="vertical" />
        </ChartCard>
      </div>

      <Card className="border-border/80 shadow-none">
        <CardHeader className="pb-2">
          <CardTitle className="text-base font-semibold">Price changes to watch</CardTitle>
          <CardDescription className="leading-relaxed">
            Materials whose average buy price changed by more than 10% from one month to the next.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {costDrift.loading ? (
            <p className="text-sm text-muted-foreground">Loading…</p>
          ) : costDrift.error ? (
            <p className="text-sm text-muted-foreground">Price changes could not be loaded.</p>
          ) : drifted.length === 0 ? (
            <p className="text-sm text-muted-foreground">No big price swings right now.</p>
          ) : (
            <ul className="space-y-2">
              {drifted.slice(0, 8).map((row, i) => (
                <li
                  key={`${row.raw_material_id || row.provider_id || i}`}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border/70 px-3 py-2.5 text-sm"
                >
                  <div>
                    <div className="font-medium">
                      {row.raw_material_name ||
                        row.provider_name ||
                        shortId(row.raw_material_id || row.provider_id)}
                    </div>
                    <div className="text-muted-foreground">
                      {formatCurrency(row.prev_avg_price ?? row.previous_price)} →{" "}
                      {formatCurrency(row.avg_price ?? row.current_price)}
                    </div>
                  </div>
                  <Badge variant={Math.abs(row.pct_change ?? 0) >= 20 ? "destructive" : "secondary"}>
                    {row.pct_change == null ? "—" : `${formatNumber(row.pct_change)}%`}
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
