import { useMemo } from "react";
import { useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { RecordDetailPage } from "@/shared/components/Detail/RecordDetailPage";
import { useRecordDetail } from "@/shared/hooks/useRecordDetail";
import {
  fetchFinalProductById,
  fetchIntermediaryById,
  fetchWasteById,
} from "@/modules/production/services/productionService";

const ENTITY_CONFIG = {
  intermediary: {
    titleKey: "production.detail.intermediary",
    fetch: fetchIntermediaryById,
  },
  final: {
    titleKey: "production.detail.final",
    fetch: fetchFinalProductById,
  },
  waste: {
    titleKey: "production.detail.waste",
    fetch: fetchWasteById,
  },
};

/** Dedicated production record page (`/production/:entity/:id`). */
export function ProductionRecordPage() {
  const { t } = useTranslation();
  const { entity } = useParams();
  const config = ENTITY_CONFIG[entity];
  const fetchById = useMemo(() => config?.fetch, [config]);
  const { record, loading, error } = useRecordDetail(fetchById);

  if (!config) {
    return (
      <RecordDetailPage
        title={t("common.error")}
        backTo="/production"
        error={t("common.recordNotFound")}
        record={null}
        loading={false}
      />
    );
  }

  return (
    <RecordDetailPage
      title={t(config.titleKey)}
      backTo="/production"
      loading={loading}
      error={error}
      record={record}
    />
  );
}
