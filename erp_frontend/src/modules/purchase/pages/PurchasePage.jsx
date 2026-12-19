import { useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { useTranslation } from "react-i18next";
import { OperationsPanel } from "@/modules/purchase/components/OperationsPanel";
import { ProvidersPanel } from "@/modules/purchase/components/ProvidersPanel";
import { PurchasersPanel } from "@/modules/purchase/components/PurchasersPanel";
import { RawMaterialsPanel } from "@/modules/purchase/components/RawMaterialsPanel";
import { loadPurchaseData, loadRawMaterialsOnly } from "@/modules/purchase/purchaseSlice";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { canWritePurchase } from "@/modules/auth/permissions";
import { Loader } from "@/shared/components/Loader/Loader";
import { ModuleAccessBadges, ModulePageHeader } from "@/shared/components/Page/ModulePageHeader";
import { Alert, AlertDescription, AlertTitle } from "@/shared/components/ui/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/shared/components/ui/tabs";

/** Purchase module: materials, providers, operations (RBAC-aware). */
export function PurchasePage() {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const { user, access } = useAuth();
  const canWrite = canWritePurchase(user);
  const { rawMaterials, providers, purchasers, purchases, loading, error } = useSelector((s) => s.purchase);

  useEffect(() => {
    if (access.purchaseFull) {
      dispatch(loadPurchaseData());
    } else if (access.purchase) {
      dispatch(loadRawMaterialsOnly());
    }
  }, [dispatch, access.purchase, access.purchaseFull]);

  async function refresh() {
    if (access.purchaseFull) {
      await dispatch(loadPurchaseData());
    } else {
      await dispatch(loadRawMaterialsOnly());
    }
  }

  if (loading && !rawMaterials.length && !purchases.length) {
    return <Loader label={t("common.loading")} />;
  }

  const tabs = access.purchaseFull
    ? [
        { id: "materials", labelKey: "purchase.tabs.materials" },
        { id: "providers", labelKey: "purchase.tabs.providers" },
        { id: "purchasers", labelKey: "purchase.tabs.purchasers" },
        { id: "operations", labelKey: "purchase.tabs.operations" },
      ]
    : [{ id: "materials", labelKey: "purchase.tabs.materials" }];

  return (
    <div className="space-y-6">
      <ModulePageHeader
        title={t("purchase.title")}
        subtitle={t("purchase.subtitle")}
        badges={
          <ModuleAccessBadges
            department={user?.department}
            role={user?.role}
            readOnly={!access.purchaseFull}
            readOnlyLabel={t("purchase.materialsOnly")}
          />
        }
      />

      {error && (
        <Alert variant="destructive">
          <AlertTitle>{t("purchase.loadError")}</AlertTitle>
          <AlertDescription>{String(error)}</AlertDescription>
        </Alert>
      )}

      <Tabs defaultValue="materials" className="space-y-4">
        <TabsList>
          {tabs.map((tab) => (
            <TabsTrigger key={tab.id} value={tab.id}>
              {t(tab.labelKey)}
            </TabsTrigger>
          ))}
        </TabsList>

        <TabsContent value="materials">
          <RawMaterialsPanel materials={rawMaterials} canWrite={canWrite} onRefresh={refresh} />
        </TabsContent>

        {access.purchaseFull && (
          <>
            <TabsContent value="providers">
              <ProvidersPanel providers={providers} canWrite={canWrite} onRefresh={refresh} />
            </TabsContent>
            <TabsContent value="purchasers">
              <PurchasersPanel purchasers={purchasers} canWrite={canWrite} onRefresh={refresh} />
            </TabsContent>
            <TabsContent value="operations">
              <OperationsPanel
                purchases={purchases}
                materials={rawMaterials}
                providers={providers}
                purchasers={purchasers}
                canWrite={canWrite}
                onRefresh={refresh}
              />
            </TabsContent>
          </>
        )}
      </Tabs>
    </div>
  );
}
