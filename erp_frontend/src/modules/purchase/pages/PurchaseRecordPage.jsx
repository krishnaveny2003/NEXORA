import { useMemo } from "react";
import { useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { RecordDetailPage } from "@/shared/components/Detail/RecordDetailPage";
import { useRecordDetail } from "@/shared/hooks/useRecordDetail";
import {
  fetchProviderById,
  fetchPurchaseById,
  fetchRawMaterialById,
} from "@/modules/purchase/services/purchaseService";
import { purchaseApi } from "@/shared/services/axios";

async function fetchPurchaserById(id) {
  const { data } = await purchaseApi.get(`/purchasers/${id}`);
  return data;
}

const ENTITY_CONFIG = {
  materials: {
    titleKey: "purchase.detail.material",
    fetch: fetchRawMaterialById,
  },
  providers: {
    titleKey: "purchase.detail.provider",
    fetch: fetchProviderById,
  },
  purchasers: {
    titleKey: "purchase.detail.purchaser",
    fetch: fetchPurchaserById,
  },
  operations: {
    titleKey: "purchase.detail.operation",
    fetch: fetchPurchaseById,
  },
};

/** Dedicated purchase record page (`/purchase/:entity/:id`). */
export function PurchaseRecordPage() {
  const { t } = useTranslation();
  const { entity } = useParams();
  const config = ENTITY_CONFIG[entity];
  const fetchById = useMemo(() => config?.fetch, [config]);
  const { record, loading, error } = useRecordDetail(fetchById);

  if (!config) {
    return (
      <RecordDetailPage
        title={t("common.error")}
        backTo="/purchase"
        error={t("common.recordNotFound")}
        record={null}
        loading={false}
      />
    );
  }

  return (
    <RecordDetailPage
      title={t(config.titleKey)}
      subtitle={entity === "operations" ? record?.status : undefined}
      backTo="/purchase"
      loading={loading}
      error={error}
      record={record}
    />
  );
}
