import { DollarSign, Hash, Package } from "lucide-react";
import { useTranslation } from "react-i18next";
import { KpiStatCard } from "@/modules/dashboard/components/KpiStatCard";
import { formatCurrency, formatNumber } from "@/shared/utils/format";

/** Sales KPIs from GetSalesInfo (loaded with page data). */
export function SalesSummaryCard({ info }) {
  const { t } = useTranslation();
  if (!info) return null;

  return (
    <div className="grid gap-3 sm:grid-cols-3">
      <KpiStatCard
        label={t("sales.revenue")}
        value={formatCurrency(info.total_sales_amount)}
        hint={t("sales.revenueHint")}
        icon={DollarSign}
      />
      <KpiStatCard
        label={t("sales.unitsSold")}
        value={formatNumber(info.total_quantity_sold)}
        hint={t("sales.unitsHint")}
        icon={Package}
      />
      <KpiStatCard
        label={t("sales.orders")}
        value={formatNumber(info.sale_count)}
        hint={t("sales.ordersHint")}
        icon={Hash}
      />
    </div>
  );
}
