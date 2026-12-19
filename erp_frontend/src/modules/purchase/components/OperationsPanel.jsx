import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { PURCHASE_STATUSES } from "@/modules/purchase/constants/purchaseStatuses";
import {
  createPurchase,
  deletePurchase,
  downloadPurchasePdf,
  exportPurchasesExcel,
  fetchPurchasingOutbox,
  retryInventoryNotify,
  updatePurchase,
  updatePurchaseStatus,
} from "@/modules/purchase/services/purchaseService";
import { SupplyChainTraceDrawer } from "@/modules/purchase/components/SupplyChainTraceDrawer";
import { getApiErrorMessage } from "@/shared/utils/apiError";
import { filterPurchases } from "@/modules/purchase/utils/clientSearch";
import {
  buildMaterialMap,
  buildProviderMap,
  buildPurchaserMap,
  formatDateTime,
  shortUuid,
} from "@/modules/purchase/utils/lookups";
import { DataTable } from "@/shared/components/DataTable/DataTable";
import { AppDialog } from "@/shared/components/AppDialog/AppDialog";
import { FormField } from "@/shared/components/Form/FormField";
import { SelectField } from "@/shared/components/Form/SelectField";
import { SearchInput } from "@/shared/components/Search/SearchInput";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Badge } from "@/shared/components/ui/badge";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { ArrowRight, Download, FileText, GitBranch, Pencil, Plus, RefreshCw, RotateCcw, Trash2 } from "lucide-react";

const STATUS_TRANSITIONS = {
  pending: ["confirmed", "cancelled"],
  confirmed: ["received", "cancelled"],
  received: ["paid"],
  paid: [],
  cancelled: [],
};

const STATUS_ACTION_LABEL_KEYS = {
  confirmed: "purchase.confirm",
  received: "purchase.markReceived",
  paid: "purchase.markPaid",
  cancelled: "common.cancel",
};

const statusVariant = {
  pending: "secondary",
  confirmed: "default",
  received: "outline",
  paid: "default",
  cancelled: "destructive",
};

function materialIdOf(row) {
  return row.raw_material_id || row.raw_material;
}

function providerIdOf(row) {
  return row.provider_id || row.provider;
}

function purchaserIdOf(row) {
  return row.purchaser_id || row.purchaser;
}

function notifyNeedsAttention(row, failedOutboxIds) {
  if (row.status !== "received") return false;
  const status = row.inventory_notification_status || row.inventory_notification?.status;
  if (!status || status === "failed" || status === "missing") return true;
  if (failedOutboxIds.has(row.operation_id)) return true;
  return false;
}

/** Purchase operations tab. */
export function OperationsPanel({ purchases, materials, providers, purchasers, canWrite, onRefresh }) {
  const { t } = useTranslation();
  const [textSearch, setTextSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [materialFilter, setMaterialFilter] = useState("all");
  const [providerFilter, setProviderFilter] = useState("all");
  const [error, setError] = useState(null);
  const [dialog, setDialog] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [advancingId, setAdvancingId] = useState(null);
  const [retryingId, setRetryingId] = useState(null);
  const [traceId, setTraceId] = useState(null);
  const [failedOutboxIds, setFailedOutboxIds] = useState(() => new Set());

  const materialMap = useMemo(() => buildMaterialMap(materials), [materials]);
  const providerMap = useMemo(() => buildProviderMap(providers), [providers]);
  const purchaserMap = useMemo(() => buildPurchaserMap(purchasers), [purchasers]);

  const materialOptions = materials.map((m) => ({
    value: m.raw_material_id,
    label: m.raw_material_name,
  }));
  const providerOptions = providers.map((p) => ({
    value: p.provider_id,
    label: providerMap.get(p.provider_id),
  }));
  const purchaserOptions = purchasers.map((p) => ({
    value: p.purchaser_id,
    label: purchaserMap.get(p.purchaser_id),
  }));

  async function loadFailedOutbox() {
    try {
      const page = await fetchPurchasingOutbox({ status: "failed", limit: 1000 });
      const ids = new Set((page.items || []).map((row) => row.aggregate_id));
      setFailedOutboxIds(ids);
    } catch {
      setFailedOutboxIds(new Set());
    }
  }

  useEffect(() => {
    loadFailedOutbox();
  }, [purchases]);

  const filteredRows = useMemo(
    () =>
      filterPurchases(
        purchases,
        {
          text: textSearch,
          status: statusFilter,
          startDate: startDate || null,
          endDate: endDate || null,
          rawMaterialId: materialFilter,
          providerId: providerFilter,
        },
        materialMap,
        providerMap
      ),
    [
      purchases,
      textSearch,
      statusFilter,
      startDate,
      endDate,
      materialFilter,
      providerFilter,
      materialMap,
      providerMap,
    ]
  );

  const hasActiveFilters =
    Boolean(textSearch.trim()) ||
    statusFilter !== "all" ||
    startDate ||
    endDate ||
    materialFilter !== "all" ||
    providerFilter !== "all";

  function resetFilters() {
    setTextSearch("");
    setStatusFilter("all");
    setStartDate("");
    setEndDate("");
    setMaterialFilter("all");
    setProviderFilter("all");
  }

  /** Reload purchases from the server. */
  async function handleReload() {
    setRefreshing(true);
    setError(null);
    try {
      await onRefresh();
      await loadFailedOutbox();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to reload"));
    } finally {
      setRefreshing(false);
    }
  }

  async function handleDelete(row) {
    if (!window.confirm(t("purchase.deleteConfirm"))) {
      return;
    }
    setError(null);
    try {
      await deletePurchase(row.operation_id);
      await onRefresh();
    } catch (err) {
      setError(getApiErrorMessage(err, "Delete failed"));
    }
  }

  async function handleExport() {
    setExporting(true);
    try {
      await exportPurchasesExcel();
    } catch (err) {
      setError(getApiErrorMessage(err, "Export failed"));
    } finally {
      setExporting(false);
    }
  }

  async function handleAdvanceStatus(row, nextStatus) {
    setAdvancingId(row.operation_id);
    setError(null);
    try {
      await updatePurchaseStatus(row.operation_id, nextStatus);
      await onRefresh();
      await loadFailedOutbox();
    } catch (err) {
      setError(getApiErrorMessage(err, "Status update failed"));
    } finally {
      setAdvancingId(null);
    }
  }

  async function handleRetryNotify(row) {
    setRetryingId(row.operation_id);
    setError(null);
    try {
      await retryInventoryNotify(row.operation_id);
      await onRefresh();
      await loadFailedOutbox();
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not retry stock update"));
    } finally {
      setRetryingId(null);
    }
  }

  async function handleDownloadPdf(row) {
    try {
      await downloadPurchasePdf(row.operation_id);
    } catch (err) {
      setError(getApiErrorMessage(err, "PDF download failed"));
    }
  }

  return (
    <Card>
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 space-y-0">
        <div>
          <CardTitle>{t("purchase.ordersTitle")}</CardTitle>
          <CardDescription>{t("purchase.ordersDesc")}</CardDescription>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={handleReload} disabled={refreshing}>
            <RefreshCw className={`mr-1 h-4 w-4 ${refreshing ? "animate-spin" : ""}`} />
            {t("common.reload")}
          </Button>
          <Button size="sm" variant="outline" onClick={handleExport} disabled={exporting}>
            <Download className="mr-1 h-4 w-4" />
            {exporting ? t("common.exporting") : t("common.exportExcel")}
          </Button>
          {canWrite && (
            <Button size="sm" onClick={() => setDialog({ mode: "create" })}>
              <Plus className="mr-1 h-4 w-4" />
              {t("purchase.newPurchase")}
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <SearchInput
          value={textSearch}
          onChange={setTextSearch}
          onClear={() => setTextSearch("")}
          placeholder="Search material, provider, status, ID…"
        />

        <div className="grid gap-3 rounded-lg border bg-muted/30 p-4 md:grid-cols-2 lg:grid-cols-3">
          <SelectField
            label="Status"
            value={statusFilter}
            onValueChange={setStatusFilter}
            placeholder="All statuses"
            options={[{ value: "all", label: t("purchase.allStatuses") }, ...PURCHASE_STATUSES]}
          />
          <FormField
            label={t("common.from")}
            id="start-date"
            type="datetime-local"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
          />
          <FormField
            label={t("common.to")}
            id="end-date"
            type="datetime-local"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
          />
          <SelectField
            label={t("common.material")}
            value={materialFilter}
            onValueChange={setMaterialFilter}
            placeholder={t("purchase.allMaterials")}
            options={[{ value: "all", label: t("purchase.allMaterials") }, ...materialOptions]}
          />
          <SelectField
            label={t("purchase.supplier")}
            value={providerFilter}
            onValueChange={setProviderFilter}
            placeholder={t("purchase.allSuppliers")}
            options={[{ value: "all", label: t("purchase.allSuppliers") }, ...providerOptions]}
          />
          <div className="flex items-end md:col-span-2 lg:col-span-1">
            <Button type="button" variant="outline" onClick={resetFilters} disabled={!hasActiveFilters}>
              {t("common.clearFilters")}
            </Button>
          </div>
        </div>

        {error && (
          <Alert variant="destructive">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        <DataTable
          getRowHref={(r) => `/purchase/operations/${r.operation_id}`}
          columns={[
            {
              key: "status",
              label: "Status",
              render: (r) => {
                const notifyStatus = r.inventory_notification_status || r.inventory_notification?.status;
                const needsRetry = notifyNeedsAttention(r, failedOutboxIds);
                return (
                  <div className="flex flex-col gap-1">
                    <Badge variant={statusVariant[r.status] || "secondary"} className="w-fit capitalize">
                      {r.status}
                    </Badge>
                    {r.status === "received" && notifyStatus === "pending_validation" && (
                      <span className="text-xs text-muted-foreground">{t("purchase.waitingStockCheck")}</span>
                    )}
                    {needsRetry && (
                      <Badge variant="destructive" className="w-fit text-xs">
                        {failedOutboxIds.has(r.operation_id)
                          ? t("purchase.stockUpdateFailed")
                          : !notifyStatus
                            ? t("purchase.stockUpdateMissing")
                            : `${t("common.status")}: ${notifyStatus.replace(/_/g, " ")}`}
                      </Badge>
                    )}
                  </div>
                );
              },
            },
            {
              key: "raw_material_id",
              label: "Material",
              render: (r) => materialMap.get(materialIdOf(r)) || shortUuid(materialIdOf(r)),
            },
            {
              key: "provider_id",
              label: t("purchase.supplier"),
              render: (r) => providerMap.get(providerIdOf(r)) || shortUuid(providerIdOf(r)),
            },
            {
              key: "purchaser_id",
              label: t("purchase.boughtBy"),
              render: (r) => r.purchaser_name || purchaserMap.get(purchaserIdOf(r)) || "—",
            },
            { key: "quantity", label: t("common.quantity") },
            { key: "unit_price", label: t("common.price") },
            {
              key: "total_price",
              label: t("common.total"),
              render: (r) => (r.total_price ?? r.quantity * r.unit_price).toFixed(2),
            },
            {
              key: "expiration_date",
              label: "Expires",
              render: (r) => formatDateTime(r.expiration_date),
            },
            {
              key: "created_at",
              label: "Created",
              render: (r) => formatDateTime(r.created_at),
            },
            {
              key: "actions",
              label: "",
              render: (row) => {
                const nextStatuses = STATUS_TRANSITIONS[row.status] || [];
                const isAdvancing = advancingId === row.operation_id;
                const isRetrying = retryingId === row.operation_id;
                const needsRetry = notifyNeedsAttention(row, failedOutboxIds);
                return (
                  <div className="flex justify-end gap-1">
                    <Button
                      type="button"
                      size="icon"
                      variant="ghost"
                      aria-label="Supply chain trace"
                      onClick={() => setTraceId(row.operation_id)}
                    >
                      <GitBranch className="h-4 w-4" />
                    </Button>
                    <Button
                      type="button"
                      size="icon"
                      variant="ghost"
                      aria-label="Download PDF"
                      onClick={() => handleDownloadPdf(row)}
                    >
                      <FileText className="h-4 w-4" />
                    </Button>
                    {canWrite && needsRetry && (
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        className="h-7 px-2 text-xs"
                        disabled={isRetrying}
                        onClick={() => handleRetryNotify(row)}
                      >
                        <RotateCcw className={`mr-1 h-3 w-3 ${isRetrying ? "animate-spin" : ""}`} />
                        {t("purchase.retryStockUpdate")}
                      </Button>
                    )}
                    {canWrite && row.status === "pending" && (
                      <Button
                        type="button"
                        size="icon"
                        variant="ghost"
                        aria-label="Edit"
                        onClick={() => setDialog({ mode: "edit", row })}
                      >
                        <Pencil className="h-4 w-4" />
                      </Button>
                    )}
                    {canWrite && nextStatuses.length > 0 && (
                      nextStatuses.map((next) => (
                        <Button
                          key={next}
                          type="button"
                          size="sm"
                          variant="outline"
                          className="h-7 px-2 text-xs"
                          disabled={isAdvancing}
                          onClick={() => handleAdvanceStatus(row, next)}
                        >
                          <ArrowRight className="mr-1 h-3 w-3" />
                          {t(STATUS_ACTION_LABEL_KEYS[next] || next)}
                        </Button>
                      ))
                    )}
                    {canWrite && (row.status === "pending" || row.status === "cancelled") && (
                      <Button
                        type="button"
                        size="icon"
                        variant="ghost"
                        aria-label="Delete"
                        onClick={() => handleDelete(row)}
                      >
                        <Trash2 className="h-4 w-4 text-destructive" />
                      </Button>
                    )}
                  </div>
                );
              },
            },
          ]}
          rows={filteredRows}
          emptyTitle={t("purchase.noOrders")}
          emptyMessage={
            hasActiveFilters ? t("purchase.noOrdersFilter") : t("purchase.noOrdersEmpty")
          }
        />
      </CardContent>

      {dialog && (
        <PurchaseDialog
          open
          mode={dialog.mode}
          row={dialog.row}
          providerOptions={providerOptions}
          materialOptions={materialOptions}
          purchaserOptions={purchaserOptions}
          onClose={() => setDialog(null)}
          onSuccess={async () => {
            setDialog(null);
            await onRefresh();
          }}
        />
      )}

      <SupplyChainTraceDrawer
        operationId={traceId}
        onClose={() => setTraceId(null)}
      />
    </Card>
  );
}

function PurchaseDialog({
  open,
  mode,
  row,
  materialOptions,
  providerOptions,
  purchaserOptions,
  onClose,
  onSuccess,
}) {
  const [rawMaterial, setRawMaterial] = useState(materialIdOf(row) || "");
  const [provider, setProvider] = useState(providerIdOf(row) || "");
  const [purchaser, setPurchaser] = useState(purchaserIdOf(row) || "");
  const [quantity, setQuantity] = useState(row?.quantity?.toString() || "");
  const [unitPrice, setUnitPrice] = useState(row?.unit_price?.toString() || "");
  const [notes, setNotes] = useState(row?.notes || "");
  const [expiration, setExpiration] = useState(
    row?.expiration_date ? row.expiration_date.slice(0, 10) : ""
  );
  const [status, setStatus] = useState(row?.status || "pending");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    const expirationDate = expiration ? new Date(expiration).toISOString() : null;
    try {
      if (mode === "create") {
        await createPurchase({
          raw_material_id: rawMaterial,
          provider_id: provider,
          purchaser_id: purchaser,
          quantity: Number(quantity),
          unit_price: Number(unitPrice),
          notes: notes || null,
          expiration_date: expirationDate,
        });
      } else {
        await updatePurchase(row.operation_id, {
          raw_material_id: rawMaterial,
          provider_id: provider,
          quantity: Number(quantity),
          unit_price: Number(unitPrice),
          notes: notes || null,
          expiration_date: expirationDate,
        });
        if (status !== row.status) {
          await updatePurchaseStatus(row.operation_id, status);
        }
      }
      await onSuccess();
    } catch (ex) {
      setErr(getApiErrorMessage(ex, "Save failed"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppDialog
      open={open}
      onOpenChange={onClose}
      title={mode === "create" ? "Record purchase" : "Edit purchase"}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <SelectField
          label="Raw material"
          value={rawMaterial}
          onValueChange={setRawMaterial}
          placeholder="Select material"
          required
          options={materialOptions}
        />
        <SelectField
          label="Provider"
          value={provider}
          onValueChange={setProvider}
          placeholder="Select provider"
          required
          options={providerOptions}
        />
        {mode === "create" ? (
          <SelectField
            label="Purchased by"
            value={purchaser}
            onValueChange={setPurchaser}
            placeholder="Select purchaser"
            required
            options={purchaserOptions}
          />
        ) : (
          <FormField
            label="Purchased by"
            id="purchased-by"
            value={row?.purchaser_name || "—"}
            readOnly
            disabled
          />
        )}
        <FormField label="Quantity" id="qty" type="number" value={quantity} onChange={(e) => setQuantity(e.target.value)} required />
        <FormField label="Unit price" id="price" type="number" value={unitPrice} onChange={(e) => setUnitPrice(e.target.value)} required />
        <FormField label="Notes" id="notes" value={notes} onChange={(e) => setNotes(e.target.value)} />
        <FormField
          label="Expiration date"
          id="purchase-expiration"
          type="date"
          value={expiration}
          onChange={(e) => setExpiration(e.target.value)}
        />
        {mode === "edit" && (
          <SelectField
            label="Status"
            value={status}
            onValueChange={setStatus}
            options={PURCHASE_STATUSES}
          />
        )}
        {err && (
          <Alert variant="destructive">
            <AlertDescription>{err}</AlertDescription>
          </Alert>
        )}
        <Button
          type="submit"
          disabled={
            saving
            || !materialOptions.length
            || !providerOptions.length
            || (mode === "create" && !purchaser)
            || (mode === "create" && !purchaserOptions.length)
          }
        >
          {saving ? "Saving…" : "Save"}
        </Button>
      </form>
    </AppDialog>
  );
}
