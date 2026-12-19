import { useMemo, useState } from "react";
import {
  createRawMaterial,
  deleteRawMaterial,
  exportRawMaterialsExcel,
  downloadRawMaterialPdf,
  updateRawMaterial,
} from "@/modules/purchase/services/purchaseService";
import { getApiErrorMessage } from "@/shared/utils/apiError";
import { filterMaterialsClient } from "@/modules/purchase/utils/clientSearch";
import { DataTable } from "@/shared/components/DataTable/DataTable";
import { AppDialog } from "@/shared/components/AppDialog/AppDialog";
import { FormField } from "@/shared/components/Form/FormField";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { SearchInput } from "@/shared/components/Search/SearchInput";
import { formatDateTime } from "@/shared/utils/format";
import { Download, FileText, Pencil, Plus, Trash2 } from "lucide-react";

/** Raw materials tab. */
export function RawMaterialsPanel({ materials, canWrite, onRefresh }) {
  const [query, setQuery] = useState("");
  const [dialog, setDialog] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [exporting, setExporting] = useState(false);

  async function handleExport() {
    setExporting(true);
    try {
      await exportRawMaterialsExcel();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Export failed"));
    } finally {
      setExporting(false);
    }
  }

  const displayRows = useMemo(
    () => filterMaterialsClient(materials, query),
    [materials, query]
  );

  async function handleDownloadPdf(row) {
    setActionError(null);
    try {
      await downloadRawMaterialPdf(row.raw_material_id, row.raw_material_name);
    } catch (err) {
      setActionError(getApiErrorMessage(err, "PDF download failed"));
    }
  }

  async function handleDelete(row) {
    if (!window.confirm(`Delete material "${row.raw_material_name}"?`)) {
      return;
    }
    setActionError(null);
    try {
      await deleteRawMaterial(row.raw_material_id);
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
          <CardTitle>Materials</CardTitle>
          <CardDescription>
            What you buy — search by name or code, then keep the list up to date.
          </CardDescription>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant="outline" onClick={handleExport} disabled={exporting}>
            <Download className="mr-1 h-4 w-4" />
            {exporting ? "Exporting…" : "Export Excel"}
          </Button>
          {canWrite && (
            <Button size="sm" onClick={() => setDialog({ mode: "create" })}>
              <Plus className="mr-1 h-4 w-4" />
              Add material
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <SearchInput
          value={query}
          onChange={setQuery}
          onClear={() => setQuery("")}
          placeholder="Search by name or label…"
        />

        {actionError && (
          <Alert variant="destructive">
            <AlertDescription>{actionError}</AlertDescription>
          </Alert>
        )}

        <DataTable
          getRowHref={(r) => `/purchase/materials/${r.raw_material_id}`}
          columns={[
            { key: "raw_material_label", label: "Label" },
            { key: "raw_material_name", label: "Name" },
            {
              key: "expiration_date",
              label: "Expires",
              render: (r) => formatDateTime(r.expiration_date),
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
                    aria-label="Download barcode PDF"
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

      {dialog && (
        <MaterialDialog
          open
          mode={dialog.mode}
          row={dialog.row}
          onClose={() => setDialog(null)}
          onSuccess={async () => {
            setDialog(null);
            setQuery("");
            await onRefresh();
          }}
        />
      )}
    </Card>
  );
}

function MaterialDialog({ open, mode, row, onClose, onSuccess }) {
  const [label, setLabel] = useState(row?.raw_material_label || "");
  const [name, setName] = useState(row?.raw_material_name || "");
  const [expiration, setExpiration] = useState(
    row?.expiration_date ? row.expiration_date.slice(0, 10) : ""
  );
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    const payload = {
      raw_material_label: label,
      raw_material_name: name,
      expiration_date: expiration ? new Date(expiration).toISOString() : null,
    };
    try {
      if (mode === "create") {
        await createRawMaterial(payload);
      } else {
        await updateRawMaterial(row.raw_material_id, payload);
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
      title={mode === "create" ? "Add raw material" : "Edit raw material"}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <FormField label="Label" id="rm-label" value={label} onChange={(e) => setLabel(e.target.value)} required />
        <FormField label="Name" id="rm-name" value={name} onChange={(e) => setName(e.target.value)} required />
        <FormField
          label="Expiration date"
          id="rm-expiration"
          type="date"
          value={expiration}
          onChange={(e) => setExpiration(e.target.value)}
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
