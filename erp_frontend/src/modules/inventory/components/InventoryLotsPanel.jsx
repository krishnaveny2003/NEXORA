import { useMemo, useState } from "react";
import {
  createInventory,
  deleteInventory,
  downloadInventoryLotPdf,
  exportInventoryExcel,
  updateInventory,
} from "@/modules/inventory/services/inventoryService";
import {
  filterInventoryLots,
  filterInventoryLotsByDates,
} from "@/modules/inventory/utils/clientSearch";
import { DataTable } from "@/shared/components/DataTable/DataTable";
import { AppDialog } from "@/shared/components/AppDialog/AppDialog";
import { FormField } from "@/shared/components/Form/FormField";
import { SearchInput } from "@/shared/components/Search/SearchInput";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { INVENTORY_STATUSES } from "@/modules/inventory/constants/inventoryStatuses";
import { useRawMaterialLookup } from "@/shared/hooks/useRawMaterialLookup";
import { getApiErrorMessage } from "@/shared/utils/apiError";
import { formatDateTime, shortId } from "@/shared/utils/format";
import { SelectField } from "@/shared/components/Form/SelectField";
import { Badge } from "@/shared/components/ui/badge";
import { Download, FileText, GitBranch, Pencil, Plus, RefreshCw, Trash2 } from "lucide-react";
import { SupplyChainTraceDrawer } from "@/modules/purchase/components/SupplyChainTraceDrawer";

function materialIdOf(row) {
  return row?.raw_material_id || row?.raw_material;
}

/** Stock lots tab. */
export function InventoryLotsPanel({ items, canWrite, onRefresh }) {
  const { getName } = useRawMaterialLookup();
  const [query, setQuery] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [dialog, setDialog] = useState(null);
  const [traceLotId, setTraceLotId] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [exporting, setExporting] = useState(false);

  const displayRows = useMemo(() => {
    let rows = filterInventoryLotsByDates(items, startDate, endDate);
    rows = filterInventoryLots(rows, query);
    return rows;
  }, [items, query, startDate, endDate]);

  async function handleExport() {
    setExporting(true);
    try {
      await exportInventoryExcel();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Export failed"));
    } finally {
      setExporting(false);
    }
  }

  async function handleDownloadPdf(row) {
    try {
      await downloadInventoryLotPdf(row.id);
    } catch (err) {
      setActionError(getApiErrorMessage(err, "PDF download failed"));
    }
  }

  async function handleDelete(row) {
    if (!window.confirm("Remove this stock lot?")) return;
    setActionError(null);
    try {
      await deleteInventory(row.id);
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
          <CardTitle>Lots on hand</CardTitle>
          <CardDescription>
            Material currently in stock — search by name, quantity, or entry date.
          </CardDescription>
        </div>
        <div className="flex gap-2">
          <Button type="button" variant="outline" size="sm" onClick={onRefresh}>
            <RefreshCw className="mr-1 h-4 w-4" />
            Reload
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={handleExport} disabled={exporting}>
            <Download className="mr-1 h-4 w-4" />
            {exporting ? "Exporting…" : "Export Excel"}
          </Button>
          {canWrite && (
            <Button size="sm" onClick={() => setDialog({ mode: "create" })}>
              <Plus className="mr-1 h-4 w-4" />
              Add lot
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <SearchInput
          value={query}
          onChange={setQuery}
          onClear={() => setQuery("")}
          placeholder="Search by material id, quantity, or dates…"
        />
        <div className="grid gap-3 sm:grid-cols-2">
          <FormField
            label="Entry from"
            id="inv_start"
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
          />
          <FormField
            label="Entry to"
            id="inv_end"
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
          />
        </div>
        {actionError && (
          <Alert variant="destructive">
            <AlertDescription>{actionError}</AlertDescription>
          </Alert>
        )}

        <DataTable
          getRowHref={(r) => `/inventory/lots/${r.id}`}
          columns={[
            { key: "id", label: "Lot", render: (r) => shortId(r.id) },
            {
              key: "raw_material_id",
              label: "Material",
              render: (r) => getName(materialIdOf(r)),
            },
            { key: "quantity", label: "Quantity" },
            {
              key: "status",
              label: "Status",
              render: (r) => (
                <Badge variant="outline" className="w-fit">
                  {r.status}
                </Badge>
              ),
            },
            { key: "entry_date", label: "Entry", render: (r) => formatDateTime(r.entry_date) },
            { key: "exit_date", label: "Exit", render: (r) => formatDateTime(r.exit_date) },
            { key: "expiration_date", label: "Expires", render: (r) => formatDateTime(r.expiration_date) },
            {
              key: "actions",
              label: "",
              render: (row) => (
                <div className="flex justify-end gap-1">
                  <Button
                    type="button"
                    size="icon"
                    variant="ghost"
                    aria-label="Trace supply chain"
                    onClick={() => setTraceLotId(row.id)}
                  >
                    <GitBranch className="h-4 w-4" />
                  </Button>
                  <Button
                    type="button"
                    size="icon"
                    variant="ghost"
                    aria-label="Download label PDF"
                    onClick={() => handleDownloadPdf(row)}
                  >
                    <FileText className="h-4 w-4" />
                  </Button>
                  {canWrite && (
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
                        size="icon"
                        variant="ghost"
                        aria-label="Delete"
                        onClick={() => handleDelete(row)}
                      >
                        <Trash2 className="h-4 w-4 text-destructive" />
                      </Button>
                    </>
                  )}
                </div>
              ),
            },
          ]}
          rows={displayRows}
        />
      </CardContent>

      <SupplyChainTraceDrawer
        inventoryId={traceLotId}
        onClose={() => setTraceLotId(null)}
      />

      {dialog && (
        <LotDialog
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

function LotDialog({ open, mode, row, onClose, onSuccess }) {
  const [rawMaterial, setRawMaterial] = useState(materialIdOf(row) || "");
  const [quantity, setQuantity] = useState(row?.quantity?.toString() || "");
  const [entryDate, setEntryDate] = useState(
    row?.entry_date ? row.entry_date.slice(0, 16) : ""
  );
  const [exitDate, setExitDate] = useState(row?.exit_date ? row.exit_date.slice(0, 16) : "");
  const [expiration, setExpiration] = useState(
    row?.expiration_date ? row.expiration_date.slice(0, 10) : ""
  );
  const [status, setStatus] = useState(row?.status || "released");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    const payload = {
      raw_material_id: rawMaterial,
      quantity: Number(quantity),
      status,
      entry_date: entryDate ? new Date(entryDate).toISOString() : null,
      exit_date: exitDate ? new Date(exitDate).toISOString() : null,
      expiration_date: expiration ? new Date(expiration).toISOString() : null,
    };
    try {
      if (mode === "create") {
        await createInventory({
          ...payload,
          entry_date: payload.entry_date || new Date().toISOString(),
        });
      } else {
        await updateInventory(row.id, payload);
      }
      await onSuccess();
    } catch (ex) {
      setErr(getApiErrorMessage(ex, "Save failed"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppDialog open={open} onOpenChange={onClose} title={mode === "create" ? "Add stock lot" : "Edit stock lot"}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <FormField
          label="Material"
          id="lot_rm"
          value={rawMaterial}
          onChange={(e) => setRawMaterial(e.target.value)}
          required
        />
        <FormField
          label="Quantity"
          id="lot_qty"
          type="number"
          step="any"
          value={quantity}
          onChange={(e) => setQuantity(e.target.value)}
          required
        />
        <FormField
          label="Entry date"
          id="lot_entry"
          type="datetime-local"
          value={entryDate}
          onChange={(e) => setEntryDate(e.target.value)}
        />
        <FormField
          label="Exit date"
          id="lot_exit"
          type="datetime-local"
          value={exitDate}
          onChange={(e) => setExitDate(e.target.value)}
        />
        <FormField
          label="Expiration date"
          id="lot_exp"
          type="date"
          value={expiration}
          onChange={(e) => setExpiration(e.target.value)}
        />
        <SelectField
          label="Status"
          value={status}
          onValueChange={setStatus}
          options={INVENTORY_STATUSES}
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
