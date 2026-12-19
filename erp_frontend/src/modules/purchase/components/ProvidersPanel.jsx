import { useMemo, useState } from "react";
import {
  createProvider,
  deleteProvider,
  exportProvidersExcel,
  updateProvider,
} from "@/modules/purchase/services/purchaseService";
import { getApiErrorMessage } from "@/shared/utils/apiError";
import { filterProvidersClient } from "@/modules/purchase/utils/clientSearch";
import { DataTable } from "@/shared/components/DataTable/DataTable";
import { AppDialog } from "@/shared/components/AppDialog/AppDialog";
import { FormField } from "@/shared/components/Form/FormField";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { SearchInput } from "@/shared/components/Search/SearchInput";
import { Download, Pencil, Plus, Trash2 } from "lucide-react";

/** Providers tab. */
export function ProvidersPanel({ providers, canWrite, onRefresh }) {
  const [query, setQuery] = useState("");
  const [dialog, setDialog] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [exporting, setExporting] = useState(false);

  async function handleExport() {
    setExporting(true);
    try {
      await exportProvidersExcel();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Export failed"));
    } finally {
      setExporting(false);
    }
  }

  const displayRows = useMemo(
    () => filterProvidersClient(providers, query),
    [providers, query]
  );

  async function handleDelete(row) {
    const label = row.company_name || `${row.first_name} ${row.last_name}`;
    if (!window.confirm(`Remove supplier "${label}"?`)) {
      return;
    }
    setActionError(null);
    try {
      await deleteProvider(row.provider_id);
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
          <CardTitle>Suppliers</CardTitle>
          <CardDescription>
            Who you buy from — search by contact, company, or email.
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
              Add supplier
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <SearchInput
          value={query}
          onChange={setQuery}
          onClear={() => setQuery("")}
          placeholder="Search name, company, or email…"
        />

        {actionError && (
          <Alert variant="destructive">
            <AlertDescription>{actionError}</AlertDescription>
          </Alert>
        )}

        <DataTable
          getRowHref={(r) => `/purchase/providers/${r.provider_id}`}
          columns={[
            { key: "first_name", label: "First name" },
            { key: "last_name", label: "Last name" },
            { key: "company_name", label: "Company", render: (r) => r.company_name || "—" },
            { key: "email", label: "Email", render: (r) => r.email || "—" },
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
        />
      </CardContent>

      {dialog && (
        <ProviderDialog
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

const emptyProvider = {
  first_name: "",
  last_name: "",
  company_name: "",
  email: "",
  phone: "",
  address: "",
  vat_number: "",
  iban: "",
};

function ProviderDialog({ open, mode, row, onClose, onSuccess }) {
  const [form, setForm] = useState(
    row
      ? {
          first_name: row.first_name || "",
          last_name: row.last_name || "",
          company_name: row.company_name || "",
          email: row.email || "",
          phone: row.phone || "",
          address: row.address || "",
          vat_number: row.vat_number || "",
          iban: row.iban || "",
        }
      : { ...emptyProvider }
  );
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  function update(field) {
    return (e) => setForm((prev) => ({ ...prev, [field]: e.target.value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    const payload = {
      ...form,
      company_name: form.company_name || null,
      email: form.email || null,
      phone: form.phone || null,
      address: form.address || null,
      vat_number: form.vat_number || null,
      iban: form.iban || null,
    };
    try {
      if (mode === "create") {
        await createProvider(payload);
      } else {
        await updateProvider(row.provider_id, payload);
      }
      await onSuccess();
    } catch (ex) {
      setErr(getApiErrorMessage(ex, "Save failed"));
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppDialog open={open} onOpenChange={onClose} title={mode === "create" ? "Add supplier" : "Edit supplier"}>
      <form onSubmit={handleSubmit} className="grid max-h-[70vh] gap-3 overflow-y-auto sm:grid-cols-2">
        <FormField label="First name" id="fn" value={form.first_name} onChange={update("first_name")} required />
        <FormField label="Last name" id="ln" value={form.last_name} onChange={update("last_name")} required />
        <div className="sm:col-span-2">
          <FormField label="Company" id="co" value={form.company_name} onChange={update("company_name")} />
        </div>
        <div className="sm:col-span-2">
          <FormField label="Email" id="em" type="email" value={form.email} onChange={update("email")} />
        </div>
        <FormField label="Phone" id="ph" value={form.phone} onChange={update("phone")} />
        <FormField label="VAT" id="vat" value={form.vat_number} onChange={update("vat_number")} />
        <div className="sm:col-span-2">
          <FormField label="Address" id="ad" value={form.address} onChange={update("address")} />
        </div>
        <FormField label="IBAN" id="iban" value={form.iban} onChange={update("iban")} />
        {err && (
          <div className="sm:col-span-2">
            <Alert variant="destructive">
              <AlertDescription>{err}</AlertDescription>
            </Alert>
          </div>
        )}
        <div className="sm:col-span-2">
          <Button type="submit" disabled={saving}>
            {saving ? "Saving…" : "Save"}
          </Button>
        </div>
      </form>
    </AppDialog>
  );
}
