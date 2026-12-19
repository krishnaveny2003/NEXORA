import { useMemo } from "react";
import { useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { RecordDetailPage } from "@/shared/components/Detail/RecordDetailPage";
import { useRecordDetail } from "@/shared/hooks/useRecordDetail";
import { fetchInventoryById } from "@/modules/inventory/services/inventoryService";
import { inventoryApi } from "@/shared/services/axios";

async function fetchNotificationById(id) {
  const { data } = await inventoryApi.get(`/notifications/${id}`);
  return data;
}

async function fetchHistoryById(id) {
  const { data } = await inventoryApi.get(`/inventory/history`, {
    params: { skip: 0, limit: 1000 },
  });
  const items = Array.isArray(data) ? data : data?.items || [];
  const row = items.find((r) => String(r.log_inventory_id || r.id) === String(id));
  if (!row) {
    const err = new Error("History entry not found");
    err.response = { status: 404 };
    throw err;
  }
  return row;
}

const ENTITY_CONFIG = {
  lots: {
    titleKey: "inventory.detail.lot",
    fetch: fetchInventoryById,
  },
  notifications: {
    titleKey: "inventory.detail.notification",
    fetch: fetchNotificationById,
  },
  history: {
    titleKey: "inventory.detail.history",
    fetch: fetchHistoryById,
  },
};

/** Dedicated stock record page (`/inventory/:entity/:id`). */
export function InventoryRecordPage() {
  const { t } = useTranslation();
  const { entity } = useParams();
  const config = ENTITY_CONFIG[entity];
  const fetchById = useMemo(() => config?.fetch, [config]);
  const { record, loading, error } = useRecordDetail(fetchById);

  if (!config) {
    return (
      <RecordDetailPage
        title={t("common.error")}
        backTo="/inventory"
        error={t("common.recordNotFound")}
        record={null}
        loading={false}
      />
    );
  }

  return (
    <RecordDetailPage
      title={t(config.titleKey)}
      subtitle={record?.status}
      backTo="/inventory"
      loading={loading}
      error={error}
      record={record}
    />
  );
}
