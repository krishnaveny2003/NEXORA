import { useState } from "react";
import { Factory, HandCoins, Link2, Percent, Users } from "lucide-react";
import { ChartCard } from "@/modules/dashboard/components/ChartCard";
import { GranularitySelect } from "@/modules/dashboard/components/GranularitySelect";
import { KpiStatCard } from "@/modules/dashboard/components/KpiStatCard";
import { SectionHeader } from "@/modules/dashboard/components/SectionHeader";
import {
  BusinessTrendChart,
  MarginTrendChart,
} from "@/modules/dashboard/components/charts/AnalyticsLineChart";
import { useAnalyticsReport } from "@/modules/dashboard/hooks/useAnalyticsReport";
import {
  fetchBusinessCorrelation,
  fetchBusinessTrend,
  fetchAuthSummary,
  fetchDashboardOverview,
  fetchMarginTrend,
  fetchPurchaseGrowth,
  fetchSalesGrowth,
} from "@/modules/dashboard/services/analyticsService";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import {
  loadDashboardFilters,
  saveDashboardFilters,
} from "@/modules/dashboard/utils/savedFilters";
import { formatPercent, spendSalesLinkLabel } from "@/modules/dashboard/utils/formatKpi";
import { formatCurrency, formatNumber } from "@/shared/utils/format";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/shared/components/ui/card";

const DOMAIN_LABELS = {
  auth: "User Management",
  inventory: "Inventory",
  production: "Production",
  purchase: "Purchasing",
  sales: "Sales",
};

function DistributionCard({ title, entries, loading, error, labelKey }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        {loading ? (
          <p className="text-sm text-muted-foreground">Loading...</p>
        ) : error ? (
          <p className="text-sm text-destructive">{String(error)}</p>
        ) : entries.length ? (
          <ul className="space-y-2">
            {entries.map((entry) => (
              <li
                key={entry[labelKey]}
                className="flex items-center justify-between gap-3 text-sm"
              >
                <span className="capitalize text-muted-foreground">
                  {entry[labelKey]}
                </span>
                <span className="font-medium">{formatNumber(entry.user_count)}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-muted-foreground">No data available.</p>
        )}
      </CardContent>
    </Card>
  );
}

function ModuleDataCard({ entries, loading, error }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">ERP module data availability</CardTitle>
      </CardHeader>
      <CardContent>
        {loading ? (
          <p className="text-sm text-muted-foreground">Loading...</p>
        ) : error ? (
          <p className="text-sm text-destructive">{String(error)}</p>
        ) : entries.length ? (
          <ul className="space-y-2">
            {entries.map((entry) => (
              <li
                key={entry.source_domain}
                className="flex items-center justify-between gap-3 text-sm"
              >
                <span>{DOMAIN_LABELS[entry.source_domain] ?? entry.source_domain}</span>
                <span className="text-muted-foreground">
                  {entry.fact_count > 0 ? `${formatNumber(entry.fact_count)} records` : "No data"}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-muted-foreground">No module data is available.</p>
        )}
      </CardContent>
    </Card>
  );
}

/** Company-wide snapshot in everyday language. */
export function AdminOverviewSection() {
  const { user } = useAuth();
  const [granularity, setGranularity] = useState(
    () => loadDashboardFilters(user).granularity || "month"
  );

  function handleGranularity(value) {
    setGranularity(value);
    saveDashboardFilters(user, { granularity: value });
  }

  const overview = useAnalyticsReport(fetchDashboardOverview, []);
  const userSummary = useAnalyticsReport(fetchAuthSummary, []);
  const businessTrend = useAnalyticsReport(
    () => fetchBusinessTrend(granularity),
    [granularity]
  );
  const marginTrend = useAnalyticsReport(
    () => fetchMarginTrend(granularity),
    [granularity]
  );
  const salesGrowth = useAnalyticsReport(() => fetchSalesGrowth(granularity), [granularity]);
  const purchaseGrowth = useAnalyticsReport(() => fetchPurchaseGrowth(granularity), [granularity]);
  const correlation = useAnalyticsReport(
    () => fetchBusinessCorrelation(granularity),
    [granularity]
  );

  const sales = overview.data?.sales;
  const purchase = overview.data?.purchase;
  const inventory = overview.data?.inventory;
  const production = overview.data?.production;

  const latestMargin =
    marginTrend.data?.points?.length > 0
      ? marginTrend.data.points[marginTrend.data.points.length - 1]
      : null;

  const link = spendSalesLinkLabel(correlation.data?.pearson_r);

  return (
    <div className="space-y-8">
      <SectionHeader
        title="At a glance"
        subtitle="Money in, money out, and whether the business is ahead after buying materials and making products."
        action={<GranularitySelect value={granularity} onChange={handleGranularity} />}
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiStatCard
          label="Money from sales"
          value={formatCurrency(sales?.total_revenue)}
          delta={salesGrowth.data?.mom_pct}
          deltaLabel="vs last period"
          icon={HandCoins}
          loading={overview.loading || salesGrowth.loading}
        />
        <KpiStatCard
          label="Money spent on purchases"
          value={formatCurrency(purchase?.total_spend)}
          delta={purchaseGrowth.data?.mom_pct}
          deltaLabel="vs last period"
          loading={overview.loading || purchaseGrowth.loading}
        />
        <KpiStatCard
          label="What's left (margin)"
          value={formatCurrency(latestMargin?.margin)}
          hint={
            latestMargin?.margin_pct != null
              ? `${formatPercent(latestMargin.margin_pct)} of sales kept after costs`
              : "Sales minus purchases and production"
          }
          icon={Percent}
          loading={marginTrend.loading}
        />
        <KpiStatCard
          label="Sales & buying link"
          value={link.title}
          hint={link.detail}
          icon={Link2}
          loading={correlation.loading}
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiStatCard
          label="Sales vs last year"
          value={formatPercent(salesGrowth.data?.yoy_pct, { signed: true })}
          hint={
            salesGrowth.data?.yoy_pct == null
              ? "Needs about a year of history"
              : "Compared with the same time last year"
          }
          loading={salesGrowth.loading}
        />
        <KpiStatCard
          label="Purchases vs last year"
          value={formatPercent(purchaseGrowth.data?.yoy_pct, { signed: true })}
          hint={
            purchaseGrowth.data?.yoy_pct == null
              ? "Needs about a year of history"
              : "Compared with the same time last year"
          }
          loading={purchaseGrowth.loading}
        />
        <KpiStatCard
          label="Stock on hand"
          value={formatNumber(inventory?.total_quantity)}
          hint="Units currently in storage"
          loading={overview.loading}
        />
        <KpiStatCard
          label="Cost to produce"
          value={formatCurrency(production?.total_production_cost)}
          icon={Factory}
          hint="What it cost to make goods"
          loading={overview.loading}
        />
      </div>

      <section className="space-y-4">
        <SectionHeader title="People and module overview" />
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <KpiStatCard
            label="Registered users"
            value={formatNumber(userSummary.data?.user_count)}
            icon={Users}
            loading={userSummary.loading}
          />
          <DistributionCard
            title="Users by department"
            entries={userSummary.data?.by_department ?? []}
            loading={userSummary.loading}
            error={userSummary.error}
            labelKey="department"
          />
          <DistributionCard
            title="Users by role"
            entries={userSummary.data?.by_role ?? []}
            loading={userSummary.loading}
            error={userSummary.error}
            labelKey="role"
          />
          <ModuleDataCard
            entries={overview.data?.facts_by_domain ?? []}
            loading={overview.loading}
            error={overview.error}
          />
        </div>
        {userSummary.error ? (
          <p className="text-sm text-destructive" role="alert">
            Unable to load the registered-user total: {String(userSummary.error)}
          </p>
        ) : null}
      </section>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Security, audit, and AI activity</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            Audit logs, security events, and AI agent activity are not available from the current APIs.
          </p>
        </CardContent>
      </Card>

      <ChartCard
        title="Sales vs purchases over time"
        description="See whether selling and buying rise and fall together."
        loading={businessTrend.loading}
        error={businessTrend.error}
        report={businessTrend.data}
        height={320}
      >
        <BusinessTrendChart points={businessTrend.data?.points} />
      </ChartCard>

      <ChartCard
        title="How margin builds up"
        description="Sales income, purchase costs, production costs, and what remains."
        loading={marginTrend.loading}
        error={marginTrend.error}
        report={marginTrend.data}
        height={300}
      >
        <MarginTrendChart points={marginTrend.data?.points} />
      </ChartCard>
    </div>
  );
}
