import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  createSale,
  deleteSale,
  downloadSaleInvoicePdf,
  exportSalesExcel,
  updateSale,
  voidSale,
} from "@/modules/sales/services/salesService";
import { fetchFinalProductById } from "@/modules/production/services/productionService";
import { filterSalesList } from "@/modules/sales/utils/clientSearch";
import { DataTable } from "@/shared/components/DataTable/DataTable";
import { AppDialog } from "@/shared/components/AppDialog/AppDialog";
import { FormField } from "@/shared/components/Form/FormField";
import { SelectField } from "@/shared/components/Form/SelectField";
import { SearchInput } from "@/shared/components/Search/SearchInput";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Badge } from "@/shared/components/ui/badge";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { getApiErrorMessage } from "@/shared/utils/apiError";
import { formatDateTime, shortId } from "@/shared/utils/format";
import { Ban, Download, FileText, Pencil, Plus, RefreshCw, Trash2 } from "lucide-react";

function productLabel(p) {
  if (!p) return "";
  const sku = p.sku || p.product_label;
  return `${sku} — ${p.product_name}`;
}

/** Sales operations tab. */
export function SalesOperationsPanel({ sales, products, canWrite, onRefresh }) {
  const { t } = useTranslation();
  const [text, setText] = useState("");
  const [productId, setProductId] = useState("all");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [dialog, setDialog] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [exporting, setExporting] = useState(false);
  const [voidingId, setVoidingId] = useState(null);

  const productMap = useMemo(() => {
    const m = new Map();
    (products || []).forEach((p) => {
      m.set(p.product_id, productLabel(p));
    });
    return m;
  }, [products]);

  const displayRows = useMemo(
    () =>
      filterSalesList(
        sales,
        { text, productId, startDate, endDate },
        productMap
      ),
    [sales, text, productId, startDate, endDate, productMap]
  );

  const hasFilters = text.trim() || productId !== "all" || startDate || endDate;

  function clearFilters() {
    setText("");
    setProductId("all");
    setStartDate("");
    setEndDate("");
  }

  async function handleExport() {
    setExporting(true);
    setActionError(null);
    try {
      await exportSalesExcel();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Export failed"));
    } finally {
      setExporting(false);
    }
  }

  async function handleDownloadPdf(row) {
    setActionError(null);
    try {
      await downloadSaleInvoicePdf(row.operation_id);
    } catch (err) {
      setActionError(getApiErrorMessage(err, "PDF download failed"));
    }
  }

  async function handleVoid(row) {
    if (!window.confirm(t("sales.cancelConfirm"))) return;
    setVoidingId(row.operation_id);
    setActionError(null);
    try {
      await voidSale(row.operation_id);
      await onRefresh();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Could not cancel sale"));
    } finally {
      setVoidingId(null);
    }
  }

  async function handleDelete(row) {
    if (row.status !== "voided") {
      setActionError(t("sales.deleteNeedCancel"));
      return;
    }
    if (!window.confirm(t("sales.deleteConfirm"))) return;
    setActionError(null);
    try {
      await deleteSale(row.operation_id);
      await onRefresh();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Delete failed"));
    }
  }

  return (
    <Card>
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 space-y-0">
        <div>
          <CardTitle>{t("sales.ordersTitle")}</CardTitle>
          <CardDescription>{t("sales.ordersDesc")}</CardDescription>
        </div>
        <div className="flex gap-2">
          <Button type="button" variant="outline" size="sm" onClick={onRefresh}>
            <RefreshCw className="mr-1 h-4 w-4" />
            {t("common.reload")}
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={handleExport} disabled={exporting}>
            <Download className="mr-1 h-4 w-4" />
            {exporting ? t("common.exporting") : t("common.exportExcel")}
          </Button>
          {canWrite && (
            <Button size="sm" onClick={() => setDialog({ mode: "create" })}>
              <Plus className="mr-1 h-4 w-4" />
              {t("sales.newSale")}
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <SearchInput
          value={text}
          onChange={setText}
          onClear={() => setText("")}
          placeholder="Search sales…"
        />
        <div className="grid gap-3 sm:grid-cols-3">
          <SelectField
            label="Product"
            value={productId}
            onValueChange={setProductId}
            options={[
              { value: "all", label: "All products" },
              ...(products || []).map((p) => ({
                value: p.product_id,
                label: p.sku || p.product_label,
              })),
            ]}
          />
          <FormField label="From" id="sale_start" type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          <FormField label="To" id="sale_end" type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
        </div>
        {hasFilters && (
          <Button type="button" variant="outline" size="sm" onClick={clearFilters}>
            Clear filters
          </Button>
        )}

        {actionError && (
          <Alert variant="destructive">
            <AlertDescription>{actionError}</AlertDescription>
          </Alert>
        )}

        <DataTable
          getRowHref={(r) => `/sales/operations/${r.operation_id}`}
          columns={[
            {
              key: "product",
              label: "Product",
              render: (r) =>
                r.sku ||
                r.product_label ||
                r.product_name ||
                productMap.get(r.product_id) ||
                shortId(r.product_id),
            },
            { key: "quantity", label: "Quantity" },
            { key: "price", label: "Unit price" },
            { key: "total_price", label: "Total" },
            {
              key: "status",
              label: "Status",
              render: (r) => (
                <Badge variant={r.status === "voided" ? "destructive" : "outline"} className="capitalize">
                  {r.status === "voided" ? t("sales.cancelled") : t("sales.recorded")}
                </Badge>
              ),
            },
            {
              key: "operation_date",
              label: "Date",
              render: (r) => formatDateTime(r.operation_date),
            },
            {
              key: "actions",
              label: "",
              render: (row) => (
                <div className="flex justify-end gap-1">
                  <Button
                    type="button"
                    size="icon"
                    variant="ghost"
                    aria-label="Download invoice PDF"
                    onClick={() => handleDownloadPdf(row)}
                  >
                    <FileText className="h-4 w-4 text-muted-foreground" />
                  </Button>
                  {canWrite && row.status !== "voided" && (
                    <>
                      <Button
                        type="button"
                        size="icon"
                        variant="ghost"
                        aria-label="Edit"
                        onClick={() => setDialog({ mode: "edit", row })}
                      >
                        <Pencil className="h-4 w-4" />
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        className="h-7 px-2 text-xs"
                        disabled={voidingId === row.operation_id}
                        onClick={() => handleVoid(row)}
                      >
                        <Ban className="mr-1 h-3 w-3" />
                        {t("sales.cancelSale")}
                      </Button>
                    </>
                  )}
                  {canWrite && row.status === "voided" && (
                    <Button
                      type="button"
                      size="icon"
                      variant="ghost"
                      aria-label="Delete voided sale"
                      onClick={() => handleDelete(row)}
                    >
                      <Trash2 className="h-4 w-4 text-destructive" />
                    </Button>
                  )}
                </div>
              ),
            },
          ]}
          rows={displayRows}
        />
      </CardContent>

      {dialog && (
        <SaleDialog
          open
          mode={dialog.mode}
          row={dialog.row}
          products={products}
          onClose={() => setDialog(null)}
          onSuccess={async () => {
            setDialog(null);
            await onRefresh();
          }}
        />
      )}
    </Card>
  );
}

function SaleDialog({ open, mode, row, products, onClose, onSuccess }) {
  const [productId, setProductId] = useState(row?.product_id || "");
  const [quantity, setQuantity] = useState(row?.quantity?.toString() || "");
  const [price, setPrice] = useState(row?.price?.toString() || "");
  const [operationDate, setOperationDate] = useState(
    row?.operation_date ? row.operation_date.slice(0, 16) : ""
  );
  const [availableQty, setAvailableQty] = useState(null);
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  const productMap = useMemo(() => {
    const m = new Map();
    (products || []).forEach((p) => m.set(p.product_id, p));
    return m;
  }, [products]);

  const selectedProduct = productMap.get(productId);
  const total = useMemo(() => {
    const qty = parseFloat(quantity);
    const unit = parseFloat(price);
    if (isNaN(qty) || isNaN(unit)) return "";
    return (qty * unit).toFixed(2);
  }, [quantity, price]);

  const qtyWarning =
    mode === "create" &&
    availableQty != null &&
    quantity &&
    Number(quantity) > availableQty;

  async function loadAvailableQty(product) {
    if (!product?.final_product_id) {
      setAvailableQty(null);
      return;
    }
    try {
      const fp = await fetchFinalProductById(product.final_product_id);
      setAvailableQty(fp?.final_product_quantity ?? null);
    } catch {
      setAvailableQty(null);
    }
  }

  function handleProductChange(id) {
    setProductId(id);
    const product = productMap.get(id);
    if (product?.latest_price?.price != null) {
      setPrice(String(product.latest_price.price));
    }
    loadAvailableQty(product);
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    const qty = Number(quantity);
    const unitPrice = Number(price);
    const payload = {
      product_id: productId,
      quantity: qty,
      price: unitPrice,
      total_price: total !== "" ? Number(total) : qty * unitPrice,
      operation_date: operationDate
        ? new Date(operationDate).toISOString()
        : new Date().toISOString(),
    };
    try {
      if (mode === "create") {
        await createSale(payload);
      } else {
        await updateSale(row.operation_id, payload);
      }
      await onSuccess();
    } catch (ex) {
      setErr(getApiErrorMessage(ex, "Save failed"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppDialog open={open} onOpenChange={onClose} title={mode === "create" ? "New sale" : "Edit sale"}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <SelectField
          label="Product"
          value={productId}
          onValueChange={handleProductChange}
          placeholder="Select product"
          required
          options={(products || []).map((p) => ({
            value: p.product_id,
            label: productLabel(p),
          }))}
        />
        {selectedProduct?.final_product_id && (
          <p className="text-sm text-muted-foreground">
            Linked finished goods: {shortId(selectedProduct.final_product_id)}
            {availableQty != null ? ` · ${availableQty} available` : ""}
          </p>
        )}
        <FormField label="Quantity" id="sale_qty" type="number" step="any" min="0.001" value={quantity} onChange={(e) => setQuantity(e.target.value)} required />
        {qtyWarning && (
          <Alert>
            <AlertDescription>
              Quantity is higher than stock on hand ({availableQty}).
            </AlertDescription>
          </Alert>
        )}
        <FormField label="Unit price" id="sale_price" type="number" step="any" min="0" value={price} onChange={(e) => setPrice(e.target.value)} required />
        {total !== "" && (
          <p className="text-sm text-muted-foreground">
            Total: <strong>{total}</strong>
          </p>
        )}
        <FormField
          label="Operation date"
          id="sale_date"
          type="datetime-local"
          value={operationDate}
          onChange={(e) => setOperationDate(e.target.value)}
        />
        {err && (
          <Alert variant="destructive">
            <AlertDescription>{err}</AlertDescription>
          </Alert>
        )}
        <Button type="submit" disabled={saving}>
          {saving ? "Saving…" : "Save"}
        </Button>
      </form>
    </AppDialog>
  );
}
