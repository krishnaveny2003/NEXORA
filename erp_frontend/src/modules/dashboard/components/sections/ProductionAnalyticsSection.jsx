import { useState } from "react";
import { Factory, Gauge, Recycle, Wallet } from "lucide-react";
import { ChartCard } from "@/modules/dashboard/components/ChartCard";
import { GranularitySelect } from "@/modules/dashboard/components/GranularitySelect";
import { KpiStatCard } from "@/modules/dashboard/components/KpiStatCard";
import { SectionHeader } from "@/modules/dashboard/components/SectionHeader";
import {
  AnalyticsLineChart,
  AnalyticsMultiLineChart,
} from "@/modules/dashboard/components/charts/AnalyticsLineChart";
import { useAnalyticsReport } from "@/modules/dashboard/hooks/useAnalyticsReport";
import {
  fetchProductionCostTrend,
  fetchProductionEfficiency,
  fetchProductionOutputTrend,
  fetchProductionSummary,
} from "@/modules/dashboard/services/analyticsService";
import { formatPercent } from "@/modules/dashboard/utils/formatKpi";
import { formatCurrency, formatNumber } from "@/shared/utils/format";

/** Production summary in plain business language. */
export function ProductionAnalyticsSection() {
  const [granularity, setGranularity] = useState("month");

  const summary = useAnalyticsReport(fetchProductionSummary, []);
  const efficiency = useAnalyticsReport(
    () => fetchProductionEfficiency(granularity),
    [granularity]
  );
  const outputTrend = useAnalyticsReport(
    () => fetchProductionOutputTrend(granularity),
    [granularity]
  );
  const costTrend = useAnalyticsReport(
    () => fetchProductionCostTrend(granularity),
    [granularity]
  );

  const kpis = summary.data;
  const eff = efficiency.data?.kpis;

  return (
    <div className="space-y-8">
      <SectionHeader
        title="Production"
        subtitle="How much you make from materials, how much is lost as waste, and what production costs."
        action={<GranularitySelect value={granularity} onChange={setGranularity} />}
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiStatCard
          label="Useful output"
          value={formatPercent(eff?.yield_pct)}
          hint="How much finished product you get from materials used"
          icon={Gauge}
          loading={efficiency.loading}
        />
        <KpiStatCard
          label="Waste vs cost"
          value={formatPercent(eff?.waste_cost_ratio_pct)}
          hint="Share of production cost lost to waste"
          icon={Recycle}
          loading={efficiency.loading}
        />
        <KpiStatCard
          label="Production cost"
          value={formatCurrency(kpis?.total_production_cost)}
          icon={Wallet}
          loading={summary.loading}
        />
        <KpiStatCard
          label="Batches made"
          value={`${formatNumber(kpis?.intermediary_count)} / ${formatNumber(kpis?.final_count)}`}
          hint="In progress / finished"
          icon={Factory}
          loading={summary.loading}
        />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <ChartCard
          title="Useful output over time"
          description="How efficiently materials turn into product each period."
          loading={efficiency.loading}
          error={efficiency.error}
          report={efficiency.data}
        >
          <AnalyticsLineChart
            points={efficiency.data?.points}
            valueFormatter={(v) => formatPercent(v)}
          />
        </ChartCard>

        <ChartCard
          title="How much was produced"
          description="In-progress batches versus finished goods."
          loading={outputTrend.loading}
          error={outputTrend.error}
          report={outputTrend.data}
        >
          <AnalyticsMultiLineChart series={outputTrend.data?.series} />
        </ChartCard>
      </div>

      <ChartCard
        title="Production cost over time"
        description="What it cost to make goods in each period."
        loading={costTrend.loading}
        error={costTrend.error}
        report={costTrend.data}
      >
        <AnalyticsLineChart points={costTrend.data?.points} />
      </ChartCard>
    </div>
  );
}
