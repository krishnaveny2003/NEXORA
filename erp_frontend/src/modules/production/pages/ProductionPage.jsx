import { useEffect, useMemo, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { ProductionEntityPanel } from "@/modules/production/components/ProductionEntityPanel";
import { loadProduction } from "@/modules/production/productionSlice";
import {
  createFinalProduct,
  createIntermediary,
  createWaste,
  deleteFinalProduct,
  deleteIntermediary,
  deleteWaste,
  updateFinalProduct,
  updateIntermediary,
  updateWaste,
} from "@/modules/production/services/productionService";
import {
  finalProductOptions,
  intermediaryOptions,
  inventoryLotOptions,
} from "@/modules/production/utils/lookups";
import {
  filterFinalProducts,
  filterIntermediaryProducts,
  filterWaste,
} from "@/modules/production/utils/clientSearch";
import { fetchInventory } from "@/modules/inventory/services/inventoryService";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { canWriteProduction } from "@/modules/auth/permissions";
import { useRawMaterialLookup } from "@/shared/hooks/useRawMaterialLookup";
import { Loader } from "@/shared/components/Loader/Loader";
import { ModuleAccessBadges, ModulePageHeader } from "@/shared/components/Page/ModulePageHeader";
import { Alert, AlertDescription, AlertTitle } from "@/shared/components/ui/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/shared/components/ui/tabs";
import { formatDateTime, shortId } from "@/shared/utils/format";
import { useTranslation } from "react-i18next";

const PRODUCT_EDIT_FIELDS = [
  { key: "production_date", label: "Production date", type: "datetime-local" },
  { key: "expiration_date", label: "Expiration date", type: "date" },
  { key: "intermediary_product_quantity", label: "Product quantity", type: "number" },
  { key: "inventory_quantity", label: "Stock used", type: "number" },
  { key: "unit_cost", label: "Unit cost", type: "number" },
  { key: "total_cost", label: "Total cost", type: "number" },
];

const FINAL_EDIT_FIELDS = [
  { key: "production_date", label: "Production date", type: "datetime-local" },
  { key: "expiration_date", label: "Expiration date", type: "date" },
  { key: "final_product_quantity", label: "Product quantity", type: "number" },
  { key: "inventory_quantity", label: "Stock used", type: "number" },
  { key: "unit_cost", label: "Unit cost", type: "number" },
  { key: "total_cost", label: "Total cost", type: "number" },
];

const WASTE_EDIT_FIELDS = [
  { key: "quantity", label: "Quantity", type: "number" },
  { key: "price", label: "Price", type: "number" },
];

/** Shared create fields for intermediary / final product forms (raw material from lot). */
function buildProductCreateFields(inventoryOpts, quantityKey, entityLabel) {
  return [
    {
      key: "inventory_id",
      label: "Inventory lot",
      type: "select",
      required: true,
      options: inventoryOpts,
      entityLabel,
    },
    { key: "production_date", label: "Production date", type: "datetime-local" },
    { key: "expiration_date", label: "Expiration date", type: "date" },
    { key: "inventory_quantity", label: "Stock used", type: "number", required: true },
    { key: quantityKey, label: "Product quantity", type: "number", required: true },
    { key: "unit_cost", label: "Unit cost", type: "number", required: true },
    { key: "total_cost", label: "Total cost", type: "number", required: true },
  ];
}

function materialIdOf(row) {
  return row?.raw_material_id || row?.raw_material;
}

/** Production module: intermediary, final products, waste. */
export function ProductionPage() {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const { user, access } = useAuth();
  const canWrite = canWriteProduction(user);
  const { getName } = useRawMaterialLookup();
  const { intermediary, finalProducts, waste, loading, error } = useSelector((s) => s.production);
  const [inventoryLots, setInventoryLots] = useState([]);
  const [lookupError, setLookupError] = useState(null);

  useEffect(() => {
    if (access.production) {
      dispatch(loadProduction());
    }
  }, [dispatch, access.production]);

  useEffect(() => {
    if (!access.production || !canWrite) return;
    let cancelled = false;
    (async () => {
      try {
        const lots = await fetchInventory({ limit: 1000 });
        if (!cancelled) {
          setInventoryLots(lots);
          setLookupError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setLookupError(err?.message || "Could not load stock lots for create forms");
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [access.production, canWrite]);

  async function refresh() {
    await dispatch(loadProduction());
  }

  const inventoryOpts = useMemo(
    () => inventoryLotOptions(inventoryLots, getName),
    [inventoryLots, getName]
  );
  const intermediaryOpts = useMemo(() => intermediaryOptions(intermediary), [intermediary]);
  const finalOpts = useMemo(() => finalProductOptions(finalProducts), [finalProducts]);

  const intermediaryCreateFields = useMemo(
    () => buildProductCreateFields(inventoryOpts, "intermediary_product_quantity", "intermediary product"),
    [inventoryOpts]
  );

  const finalCreateFields = useMemo(
    () => buildProductCreateFields(inventoryOpts, "final_product_quantity", "final product"),
    [inventoryOpts]
  );

  /** Attach raw_material_id UUID from the selected inventory lot. */
  function withRawMaterialFromLot(payload) {
    const lot = inventoryLots.find((l) => l.id === payload.inventory_id);
    if (!lot) {
      throw new Error("Selected inventory lot was not found");
    }
    return { ...payload, raw_material_id: materialIdOf(lot) };
  }

  async function handleCreateIntermediary(payload) {
    return createIntermediary(withRawMaterialFromLot(payload));
  }

  async function handleCreateFinalProduct(payload) {
    return createFinalProduct(withRawMaterialFromLot(payload));
  }

  const wasteCreateFields = useMemo(
    () => [
      {
        key: "intermediary_product_id",
        label: "Work-in-progress batch (optional)",
        type: "select",
        options: [{ value: "__none__", label: "— None —" }, ...intermediaryOpts],
        entityLabel: "scrap record",
      },
      {
        key: "final_product_id",
        label: "Finished goods batch (optional)",
        type: "select",
        options: [{ value: "__none__", label: "— None —" }, ...finalOpts],
      },
      { key: "quantity", label: "Quantity", type: "number", required: true },
      { key: "price", label: "Price", type: "number", required: true },
    ],
    [intermediaryOpts, finalOpts]
  );

  if (loading && !intermediary.length && !finalProducts.length) {
    return <Loader label={t("common.loading")} />;
  }

  const idCol = (key, label) => ({
    key,
    label,
    render: (r) => shortId(r[key]),
  });

  const materialCol = {
    key: "raw_material_id",
    label: t("common.material"),
    render: (r) => getName(materialIdOf(r)),
  };

  const lookupsReady = inventoryOpts.length > 0;

  return (
    <div className="space-y-6">
      <ModulePageHeader
        title={t("production.title")}
        subtitle={t("production.subtitle")}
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
          <AlertTitle>{t("production.loadError")}</AlertTitle>
          <AlertDescription>{String(error)}</AlertDescription>
        </Alert>
      )}

      {canWrite && lookupError && (
        <Alert variant="destructive">
          <AlertTitle>{t("production.stockListUnavailable")}</AlertTitle>
          <AlertDescription>
            {lookupError}. {t("production.stockListHint")}
          </AlertDescription>
        </Alert>
      )}

      {canWrite && !lookupsReady && !lookupError && (
        <Alert>
          <AlertDescription>{t("production.needLotsFirst")}</AlertDescription>
        </Alert>
      )}

      <Tabs defaultValue="intermediary" className="space-y-4">
        <TabsList>
          <TabsTrigger value="intermediary">{t("production.tabs.intermediary")}</TabsTrigger>
          <TabsTrigger value="final">{t("production.tabs.final")}</TabsTrigger>
          <TabsTrigger value="waste">{t("production.tabs.waste")}</TabsTrigger>
        </TabsList>

        <TabsContent value="intermediary">
          <ProductionEntityPanel
            title={t("production.wipTitle")}
            description={t("production.wipDesc")}
            rows={intermediary}
            idKey="intermediary_product_id"
            filterFn={filterIntermediaryProducts}
            columns={[
              idCol("intermediary_product_id", t("production.batch")),
              materialCol,
              { key: "intermediary_product_quantity", label: t("common.quantity") },
              { key: "unit_cost", label: t("production.unitCost") },
              { key: "total_cost", label: t("production.totalCost") },
              {
                key: "production_date",
                label: t("production.produced"),
                render: (r) => formatDateTime(r.production_date),
              },
            ]}
            editFields={PRODUCT_EDIT_FIELDS}
            createFields={lookupsReady ? intermediaryCreateFields : null}
            createButtonLabel={t("production.addWip")}
            canWrite={canWrite}
            onRefresh={refresh}
            onCreate={handleCreateIntermediary}
            onUpdate={updateIntermediary}
            onDelete={deleteIntermediary}
            getRowHref={(r) => `/production/intermediary/${r.intermediary_product_id}`}
          />
        </TabsContent>

        <TabsContent value="final">
          <ProductionEntityPanel
            title={t("production.fgTitle")}
            description={t("production.fgDesc")}
            rows={finalProducts}
            idKey="final_product_id"
            filterFn={filterFinalProducts}
            columns={[
              idCol("final_product_id", t("production.batch")),
              materialCol,
              { key: "final_product_quantity", label: t("common.quantity") },
              { key: "unit_cost", label: t("production.unitCost") },
              { key: "total_cost", label: t("production.totalCost") },
              {
                key: "production_date",
                label: t("production.produced"),
                render: (r) => formatDateTime(r.production_date),
              },
            ]}
            editFields={FINAL_EDIT_FIELDS}
            createFields={lookupsReady ? finalCreateFields : null}
            createButtonLabel={t("production.addFg")}
            canWrite={canWrite}
            onRefresh={refresh}
            onCreate={handleCreateFinalProduct}
            onUpdate={updateFinalProduct}
            onDelete={deleteFinalProduct}
            getRowHref={(r) => `/production/final/${r.final_product_id}`}
          />
        </TabsContent>

        <TabsContent value="waste">
          <ProductionEntityPanel
            title={t("production.scrapTitle")}
            description={t("production.scrapDesc")}
            rows={waste}
            idKey="waste_id"
            filterFn={filterWaste}
            columns={[
              idCol("waste_id", t("production.record")),
              {
                key: "intermediary_product_id",
                label: t("production.fromWip"),
                render: (r) => shortId(r.intermediary_product_id || r.intermediary_waste),
              },
              {
                key: "final_product_id",
                label: t("production.fromFinished"),
                render: (r) => shortId(r.final_product_id || r.final_waste),
              },
              { key: "quantity", label: t("common.quantity") },
              { key: "price", label: t("production.value") },
            ]}
            editFields={WASTE_EDIT_FIELDS}
            createFields={wasteCreateFields}
            createButtonLabel={t("production.addScrap")}
            canWrite={canWrite}
            onRefresh={refresh}
            onCreate={createWaste}
            onUpdate={updateWaste}
            onDelete={deleteWaste}
            getRowHref={(r) => `/production/waste/${r.waste_id}`}
          />
        </TabsContent>
      </Tabs>
    </div>
  );
}
