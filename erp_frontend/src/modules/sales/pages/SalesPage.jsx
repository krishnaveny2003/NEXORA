import { useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { useTranslation } from "react-i18next";
import { ProductsPanel } from "@/modules/sales/components/ProductsPanel";
import { SalesOperationsPanel } from "@/modules/sales/components/SalesOperationsPanel";
import { SalesSummaryCard } from "@/modules/sales/components/SalesSummaryCard";
import { loadSales } from "@/modules/sales/salesSlice";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { canWriteSales } from "@/modules/auth/permissions";
import { Loader } from "@/shared/components/Loader/Loader";
import { ModuleAccessBadges, ModulePageHeader } from "@/shared/components/Page/ModulePageHeader";
import { Alert, AlertDescription, AlertTitle } from "@/shared/components/ui/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/shared/components/ui/tabs";

/** Sales module: products, operations, summary (RBAC-aware). */
export function SalesPage() {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const { user, access } = useAuth();
  const canWrite = canWriteSales(user);
  const { products, sales, info, loading, error } = useSelector((s) => s.sales);

  useEffect(() => {
    if (access.sales) {
      dispatch(loadSales());
    }
  }, [dispatch, access.sales]);

  async function refresh() {
    await dispatch(loadSales());
  }

  if (loading && !products.length && !sales.length) {
    return <Loader label={t("common.loading")} />;
  }

  return (
    <div className="space-y-6">
      <ModulePageHeader
        title={t("sales.title")}
        subtitle={t("sales.subtitle")}
        badges={
          <ModuleAccessBadges
            department={user?.department}
            role={user?.role}
            readOnly={!canWrite}
            readOnlyLabel={t("common.viewOnly")}
          />
        }
      />

      {error && (
        <Alert variant="destructive">
          <AlertTitle>{t("sales.loadError")}</AlertTitle>
          <AlertDescription>{String(error)}</AlertDescription>
        </Alert>
      )}

      <SalesSummaryCard info={info} />

      <Tabs defaultValue="products" className="space-y-4">
        <TabsList>
          <TabsTrigger value="products">{t("sales.tabs.products")}</TabsTrigger>
          <TabsTrigger value="operations">{t("sales.tabs.operations")}</TabsTrigger>
        </TabsList>

        <TabsContent value="products">
          <ProductsPanel products={products} canWrite={canWrite} onRefresh={refresh} />
        </TabsContent>

        <TabsContent value="operations">
          <SalesOperationsPanel
            sales={sales}
            products={products}
            canWrite={canWrite}
            onRefresh={refresh}
          />
        </TabsContent>
      </Tabs>
    </div>
  );
}
