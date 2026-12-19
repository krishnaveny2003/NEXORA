import { useMemo } from "react";
import { useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { RecordDetailPage } from "@/shared/components/Detail/RecordDetailPage";
import { useRecordDetail } from "@/shared/hooks/useRecordDetail";
import { fetchProductById } from "@/modules/sales/services/salesService";
import { salesApi } from "@/shared/services/axios";

async function fetchSaleById(id) {
  const { data } = await salesApi.get(`/sales/${id}`);
  return data;
}

const ENTITY_CONFIG = {
  products: {
    titleKey: "sales.detail.product",
    fetch: fetchProductById,
  },
  operations: {
    titleKey: "sales.detail.operation",
    fetch: fetchSaleById,
  },
};

/** Dedicated sales record page (`/sales/:entity/:id`). */
export function SalesRecordPage() {
  const { t } = useTranslation();
  const { entity } = useParams();
  const config = ENTITY_CONFIG[entity];
  const fetchById = useMemo(() => config?.fetch, [config]);
  const { record, loading, error } = useRecordDetail(fetchById);

  if (!config) {
    return (
      <RecordDetailPage
        title={t("common.error")}
        backTo="/sales"
        error={t("common.recordNotFound")}
        record={null}
        loading={false}
      />
    );
  }

  return (
    <RecordDetailPage
      title={t(config.titleKey)}
      subtitle={record?.status || record?.product_name}
      backTo="/sales"
      loading={loading}
      error={error}
      record={record}
    />
  );
}
