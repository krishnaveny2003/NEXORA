import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  createProduct,
  deleteProduct,
  exportProductsExcel,
  updateProduct,
} from "@/modules/sales/services/salesService";
import { filterProducts } from "@/modules/sales/utils/clientSearch";
import { DataTable } from "@/shared/components/DataTable/DataTable";
import { AppDialog } from "@/shared/components/AppDialog/AppDialog";
import { FormField } from "@/shared/components/Form/FormField";
import { SearchInput } from "@/shared/components/Search/SearchInput";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { getApiErrorMessage } from "@/shared/utils/apiError";
import { shortId } from "@/shared/utils/format";
import { Download, Pencil, Plus, RefreshCw, Trash2 } from "lucide-react";

/** Product catalog tab. */
export function ProductsPanel({ products, canWrite, onRefresh }) {
  const { t } = useTranslation();
  const [query, setQuery] = useState("");
  const [dialog, setDialog] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [exporting, setExporting] = useState(false);

  const displayRows = useMemo(() => filterProducts(products, query), [products, query]);

  async function handleExport() {
    setExporting(true);
    setActionError(null);
    try {
      await exportProductsExcel();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Export failed"));
    } finally {
      setExporting(false);
    }
  }

  async function handleDelete(row) {
    if (!window.confirm(`Delete product "${row.product_name}"?`)) return;
    setActionError(null);
    try {
      await deleteProduct(row.product_id);
      setQuery("");
      await onRefresh();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Delete failed"));
    }
  }

  return (
    <Card>
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 space-y-0">
        <div>
          <CardTitle>{t("sales.catalogTitle")}</CardTitle>
          <CardDescription>{t("sales.catalogDesc")}</CardDescription>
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
              {t("sales.addProduct")}
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <SearchInput
          value={query}
          onChange={setQuery}
          onClear={() => setQuery("")}
          placeholder="Search by name, code, or price…"
        />
        {actionError && (
          <Alert variant="destructive">
            <AlertDescription>{actionError}</AlertDescription>
          </Alert>
        )}
        <DataTable
          getRowHref={(r) => `/sales/products/${r.product_id}`}
          columns={[
            { key: "sku", label: t("sales.productCode") },
            { key: "product_name", label: t("common.name") },
            {
              key: "final_product_id",
              label: t("sales.finishedGoods"),
              render: (r) => (r.final_product_id ? shortId(r.final_product_id) : "—"),
            },
            {
              key: "price",
              label: t("common.price"),
              render: (r) =>
                r.latest_price
                  ? `${r.latest_price.price} ${r.latest_price.currency}`
                  : "—",
            },
            ...(canWrite
              ? [
                  {
                    key: "actions",
                    label: "",
                    render: (row) => (
                      <div className="flex justify-end gap-1">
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
                          size="icon"
                          variant="ghost"
                          aria-label="Delete"
                          onClick={() => handleDelete(row)}
                        >
                          <Trash2 className="h-4 w-4 text-destructive" />
                        </Button>
                      </div>
                    ),
                  },
                ]
              : []),
          ]}
          rows={displayRows}
        />
      </CardContent>

      {dialog && (
        <ProductDialog
          open
          mode={dialog.mode}
          row={dialog.row}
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

function ProductDialog({ open, mode, row, onClose, onSuccess }) {
  const [sku, setSku] = useState(row?.sku || row?.product_label || "");
  const [name, setName] = useState(row?.product_name || "");
  const [finalProductId, setFinalProductId] = useState(row?.final_product_id || "");
  const [price, setPrice] = useState(row?.latest_price?.price?.toString() || "");
  const [currency, setCurrency] = useState(row?.latest_price?.currency || "USD");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    try {
      const payload = {
        sku,
        product_name: name,
        final_product_id: finalProductId.trim() || null,
      };
      if (price) {
        payload.price = Number(price);
        payload.currency = currency;
      }
      if (mode === "create") {
        await createProduct(payload);
      } else {
        await updateProduct(row.product_id, payload);
      }
      await onSuccess();
    } catch (ex) {
      setErr(getApiErrorMessage(ex, "Save failed"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppDialog open={open} onOpenChange={onClose} title={mode === "create" ? "Add product" : "Edit product"}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <FormField label="Product code" id="prod_sku" value={sku} onChange={(e) => setSku(e.target.value)} required />
        <FormField label="Name" id="prod_name" value={name} onChange={(e) => setName(e.target.value)} required />
        <FormField
          label="Final product ID (optional)"
          id="prod_fp"
          value={finalProductId}
          onChange={(e) => setFinalProductId(e.target.value)}
          placeholder="UUID from production"
        />
        <FormField label="Price (optional)" id="prod_price" type="number" step="any" value={price} onChange={(e) => setPrice(e.target.value)} />
        <FormField label="Currency" id="prod_cur" value={currency} onChange={(e) => setCurrency(e.target.value)} />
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
