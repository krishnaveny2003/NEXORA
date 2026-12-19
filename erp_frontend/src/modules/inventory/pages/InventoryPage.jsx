import { useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { useTranslation } from "react-i18next";
import { HistoryPanel } from "@/modules/inventory/components/HistoryPanel";
import { InventoryLotsPanel } from "@/modules/inventory/components/InventoryLotsPanel";
import { NotificationsPanel } from "@/modules/inventory/components/NotificationsPanel";
import { loadInventoryData } from "@/modules/inventory/inventorySlice";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { canWriteInventory } from "@/modules/auth/permissions";
import { Loader } from "@/shared/components/Loader/Loader";
import { ModuleAccessBadges, ModulePageHeader } from "@/shared/components/Page/ModulePageHeader";
import { Alert, AlertDescription, AlertTitle } from "@/shared/components/ui/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/shared/components/ui/tabs";

/** Inventory module: stock lots and history (RBAC-aware). */
export function InventoryPage() {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const { user, access } = useAuth();
  const canWrite = canWriteInventory(user);
  const { items, history, loading, error } = useSelector((s) => s.inventory);

  useEffect(() => {
    if (access.inventory) {
      refresh();
    }
  }, [dispatch, access.inventory]);

  async function refresh() {
    await dispatch(loadInventoryData());
  }

  if (loading && !items.length && !history.length) {
    return <Loader label={t("common.loading")} />;
  }

  return (
    <div className="space-y-6">
      <ModulePageHeader
        title={t("inventory.title")}
        subtitle={t("inventory.subtitle")}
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
          <AlertTitle>{t("inventory.loadError")}</AlertTitle>
          <AlertDescription>{String(error)}</AlertDescription>
        </Alert>
      )}

      <Tabs defaultValue="lots" className="space-y-4">
        <TabsList>
          <TabsTrigger value="notifications">{t("inventory.tabs.notifications")}</TabsTrigger>
          <TabsTrigger value="lots">{t("inventory.tabs.lots")}</TabsTrigger>
          <TabsTrigger value="history">{t("inventory.tabs.history")}</TabsTrigger>
        </TabsList>

        <TabsContent value="notifications">
          <NotificationsPanel canWrite={canWrite} onRefresh={refresh} />
        </TabsContent>

        <TabsContent value="lots">
          <InventoryLotsPanel items={items} canWrite={canWrite} onRefresh={refresh} />
        </TabsContent>

        <TabsContent value="history">
          <HistoryPanel history={history} lots={items} canWrite={canWrite} onRefresh={refresh} />
        </TabsContent>
      </Tabs>
    </div>
  );
}
