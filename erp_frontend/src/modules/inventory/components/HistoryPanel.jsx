import { useMemo, useState } from "react";
import {
  createInventoryHistory,
  deleteInventoryHistory,
  exportInventoryHistoryExcel,
  updateInventoryHistory,
} from "@/modules/inventory/services/inventoryService";
import { filterInventoryHistory, filterInventoryHistoryByDates } from "@/modules/inventory/utils/clientSearch";
import { DataTable } from "@/shared/components/DataTable/DataTable";
import { AppDialog } from "@/shared/components/AppDialog/AppDialog";
import { FormField } from "@/shared/components/Form/FormField";
import { SelectField } from "@/shared/components/Form/SelectField";
import { SearchInput } from "@/shared/components/Search/SearchInput";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { getApiErrorMessage } from "@/shared/utils/apiError";
import { formatDateTime, shortId } from "@/shared/utils/format";
import { Download, Pencil, Plus, RefreshCw, Trash2 } from "lucide-react";

/** Movement history tab. */
export function HistoryPanel({ history, lots, canWrite, onRefresh }) {
  const [query, setQuery] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [dialog, setDialog] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [exporting, setExporting] = useState(false);

  const displayRows = useMemo(() => {
    let rows = filterInventoryHistoryByDates(history, startDate, endDate);
    rows = filterInventoryHistory(rows, query);
    return rows;
  }, [history, query, startDate, endDate]);

  async function handleExport() {
    setExporting(true);
    try {
      await exportInventoryHistoryExcel();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Export failed"));
    } finally {
      setExporting(false);
    }
  }

  async function handleDelete(row) {
    if (!window.confirm("Remove this movement record?")) return;
    setActionError(null);
    try {
      await deleteInventoryHistory(row.log_inventory_id);
      await onRefresh();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Delete failed"));
    }
  }

  return (
    <Card>
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 space-y-0">
        <div>
          <CardTitle>Movements</CardTitle>
          <CardDescription>
            When stock was taken out or adjusted — search by lot or date.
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
              Add movement
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <SearchInput
          value={query}
          onChange={setQuery}
          onClear={() => setQuery("")}
          placeholder="Search history…"
        />
        <div className="grid gap-3 sm:grid-cols-2">
          <FormField
            label="Occurred from"
            id="hist_start"
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
          />
          <FormField
            label="Occurred to"
            id="hist_end"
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
          getRowHref={(r) => `/inventory/history/${r.log_inventory_id || r.id}`}
          columns={[
            { key: "inventory_id", label: "Lot", render: (r) => shortId(r.inventory_id) },
            { key: "exit_quantity", label: "Exit qty" },
            { key: "current_quantity", label: "Current" },
            { key: "previous_quantity", label: "Previous" },
            {
              key: "occurred_at",
              label: "Occurred",
              render: (r) => formatDateTime(r.occurred_at || r.exit_quantity_date),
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
        <HistoryDialog
          open
          mode={dialog.mode}
          row={dialog.row}
          lots={lots}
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

function HistoryDialog({ open, mode, row, lots, onClose, onSuccess }) {
  const [inventoryId, setInventoryId] = useState(row?.inventory_id || "");
  const [exitQty, setExitQty] = useState(row?.exit_quantity?.toString() || "");
  const [currentQty, setCurrentQty] = useState(row?.current_quantity?.toString() || "");
  const [prevQty, setPrevQty] = useState(row?.previous_quantity?.toString() || "");
  const [exitDate, setExitDate] = useState(
    (row?.occurred_at || row?.exit_quantity_date)
      ? (row.occurred_at || row.exit_quantity_date).slice(0, 16)
      : ""
  );
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    const payload = {
      inventory_id: inventoryId,
      exit_quantity: Number(exitQty),
      current_quantity: Number(currentQty),
      previous_quantity: Number(prevQty),
      occurred_at: exitDate
        ? new Date(exitDate).toISOString()
        : new Date().toISOString(),
    };
    try {
      if (mode === "create") {
        await createInventoryHistory(payload);
      } else {
        await updateInventoryHistory(row.log_inventory_id, payload);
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
      title={mode === "create" ? "Add movement" : "Edit movement"}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {mode === "create" ? (
          <SelectField
            label="Inventory lot"
            value={inventoryId}
            onValueChange={setInventoryId}
            placeholder="Select lot"
            required
            options={(lots || []).map((i) => ({
              value: i.id,
              label: `${shortId(i.id)} — qty ${i.quantity}`,
            }))}
          />
        ) : (
          <FormField label="Lot ID" id="hist_lot" value={inventoryId} onChange={(e) => setInventoryId(e.target.value)} required />
        )}
        <FormField label="Exit qty" id="hist_eq" type="number" step="any" value={exitQty} onChange={(e) => setExitQty(e.target.value)} required />
        <FormField label="Current qty" id="hist_cq" type="number" step="any" value={currentQty} onChange={(e) => setCurrentQty(e.target.value)} required />
        <FormField label="Previous qty" id="hist_pq" type="number" step="any" value={prevQty} onChange={(e) => setPrevQty(e.target.value)} required />
        <FormField
          label="Occurred at"
          id="hist_exit_date"
          type="datetime-local"
          value={exitDate}
          onChange={(e) => setExitDate(e.target.value)}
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
