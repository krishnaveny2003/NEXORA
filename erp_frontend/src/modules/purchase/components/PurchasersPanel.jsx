import { useMemo, useState } from "react";
import {
  createPurchaser,
  deletePurchaser,
  updatePurchaser,
} from "@/modules/purchase/services/purchaseService";
import { getApiErrorMessage } from "@/shared/utils/apiError";
import { DataTable } from "@/shared/components/DataTable/DataTable";
import { AppDialog } from "@/shared/components/AppDialog/AppDialog";
import { FormField } from "@/shared/components/Form/FormField";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { SearchInput } from "@/shared/components/Search/SearchInput";
import { Pencil, Plus, Trash2 } from "lucide-react";

/** Purchasers tab. */
export function PurchasersPanel({ purchasers, canWrite, onRefresh }) {
  const [query, setQuery] = useState("");
  const [dialog, setDialog] = useState(null);
  const [actionError, setActionError] = useState(null);

  const displayRows = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) {
      return purchasers;
    }
    return purchasers.filter((row) =>
      `${row.first_name} ${row.last_name}`.toLowerCase().includes(q)
    );
  }, [purchasers, query]);

  async function handleDelete(row) {
    const label = `${row.first_name} ${row.last_name}`;
    if (!window.confirm(`Remove buyer "${label}"?`)) {
      return;
    }
    setActionError(null);
    try {
      await deletePurchaser(row.purchaser_id);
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
          <CardTitle>Buyers</CardTitle>
          <CardDescription>
            Team members who place purchase orders on site.
          </CardDescription>
        </div>
        {canWrite && (
          <Button size="sm" onClick={() => setDialog({ mode: "create" })}>
            <Plus className="mr-1 h-4 w-4" />
            Add buyer
          </Button>
        )}
      </CardHeader>
      <CardContent className="space-y-4">
        <SearchInput
          value={query}
          onChange={setQuery}
          onClear={() => setQuery("")}
          placeholder="Search by name…"
        />

        {actionError && (
          <Alert variant="destructive">
            <AlertDescription>{actionError}</AlertDescription>
          </Alert>
        )}

        <DataTable
          getRowHref={(r) => `/purchase/purchasers/${r.purchaser_id}`}
          columns={[
            { key: "first_name", label: "First name" },
            { key: "last_name", label: "Last name" },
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
                          onClick={() => setDialog({ mode: "edit", row })}
                        >
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <Button
                          type="button"
                          size="icon"
                          variant="ghost"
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
          emptyTitle="No buyers yet"
          emptyMessage="Add the people who place purchase orders so you can assign them on each order."
        />
      </CardContent>

      {dialog && (
        <PurchaserDialog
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

function PurchaserDialog({ open, mode, row, onClose, onSuccess }) {
  const [firstName, setFirstName] = useState(row?.first_name || "");
  const [lastName, setLastName] = useState(row?.last_name || "");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    const payload = { first_name: firstName.trim(), last_name: lastName.trim() };
    try {
      if (mode === "create") {
        await createPurchaser(payload);
      } else {
        await updatePurchaser(row.purchaser_id, payload);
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
      title={mode === "create" ? "Add buyer" : "Edit buyer"}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <FormField label="First name" id="purchaser-fn" value={firstName} onChange={(e) => setFirstName(e.target.value)} required />
        <FormField label="Last name" id="purchaser-ln" value={lastName} onChange={(e) => setLastName(e.target.value)} required />
        {err && (
          <Alert variant="destructive">
            <AlertDescription>{err}</AlertDescription>
          </Alert>
        )}
        <Button type="submit" disabled={saving || !firstName.trim() || !lastName.trim()}>
          {saving ? "Saving…" : "Save"}
        </Button>
      </form>
    </AppDialog>
  );
}
