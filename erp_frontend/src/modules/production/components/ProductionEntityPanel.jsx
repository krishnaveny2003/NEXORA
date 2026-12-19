import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { DataTable } from "@/shared/components/DataTable/DataTable";
import { AppDialog } from "@/shared/components/AppDialog/AppDialog";
import { FormField } from "@/shared/components/Form/FormField";
import { SelectField } from "@/shared/components/Form/SelectField";
import { SearchInput } from "@/shared/components/Search/SearchInput";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { getApiErrorMessage } from "@/shared/utils/apiError";
import { Pencil, Plus, RefreshCw, Trash2 } from "lucide-react";

/**
 * @typedef {object} FieldConfig
 * @property {string} key
 * @property {string} label
 * @property {'text'|'number'|'datetime-local'|'date'|'select'} [type]
 * @property {boolean} [required]
 * @property {Array<{ value: string, label: string }>} [options]
 */

/**
 * Reusable production table with search, create, edit, and delete.
 */
export function ProductionEntityPanel({
  title,
  description,
  rows,
  idKey,
  filterFn,
  columns,
  editFields,
  createFields,
  canWrite,
  onRefresh,
  onCreate,
  onUpdate,
  onDelete,
  createButtonLabel = "Add",
  getRowHref,
}) {
  const { t } = useTranslation();
  const [query, setQuery] = useState("");
  const [dialog, setDialog] = useState(null);
  const [actionError, setActionError] = useState(null);

  const displayRows = useMemo(() => filterFn(rows, query), [rows, query, filterFn]);

  async function handleDelete(row) {
    const id = row[idKey];
    if (!window.confirm(t("production.deleteConfirm", { title: title.toLowerCase() }))) return;
    setActionError(null);
    try {
      await onDelete(id);
      setQuery("");
      await onRefresh();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Delete failed"));
    }
  }

  const tableColumns = [
    ...columns,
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
  ];

  const canCreate = canWrite && createFields?.length && onCreate;

  return (
    <Card>
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 space-y-0">
        <div>
          <CardTitle>{title}</CardTitle>
          {description && <CardDescription>{description}</CardDescription>}
        </div>
        <div className="flex gap-2">
          <Button type="button" variant="outline" size="sm" onClick={onRefresh}>
            <RefreshCw className="mr-1 h-4 w-4" />
            {t("common.reload")}
          </Button>
          {canCreate && (
            <Button type="button" size="sm" onClick={() => setDialog({ mode: "create" })}>
              <Plus className="mr-1 h-4 w-4" />
              {createButtonLabel}
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <SearchInput
          value={query}
          onChange={setQuery}
          onClear={() => setQuery("")}
          placeholder={`Search ${title.toLowerCase()}…`}
        />
        {actionError && (
          <Alert variant="destructive">
            <AlertDescription>{actionError}</AlertDescription>
          </Alert>
        )}
        <DataTable
          columns={tableColumns}
          rows={displayRows}
          getRowHref={getRowHref}
          emptyTitle={t("common.nothingMatches")}
          emptyMessage={
            query.trim() ? t("common.tryDifferentSearch") : t("common.addToStart")
          }
        />
      </CardContent>

      {dialog && (
        <RecordDialog
          open
          mode={dialog.mode}
          row={dialog.row}
          idKey={idKey}
          fields={dialog.mode === "create" ? createFields : editFields}
          onClose={() => setDialog(null)}
          onCreate={onCreate}
          onUpdate={onUpdate}
          onSuccess={async () => {
            setDialog(null);
            await onRefresh();
          }}
        />
      )}
    </Card>
  );
}

function buildInitialForm(fields, row) {
  const initial = {};
  fields.forEach((f) => {
    const val = row?.[f.key];
    if (f.type === "select" && !row) {
      initial[f.key] = f.options?.some((o) => o.value === "__none__") ? "__none__" : "";
      return;
    }
    if (f.type === "datetime-local" && val) {
      initial[f.key] = String(val).slice(0, 16);
    } else if (f.type === "date" && val) {
      initial[f.key] = String(val).slice(0, 10);
    } else {
      initial[f.key] = val != null ? String(val) : "";
    }
  });
  return initial;
}

function buildPayload(fields, form, { allowNullDates = false } = {}) {
  const payload = {};
  fields.forEach((f) => {
    const raw = form[f.key]?.trim();
    if (!raw || raw === "__none__") {
      if (allowNullDates && (f.type === "date" || f.type === "datetime-local")) {
        payload[f.key] = null;
      }
      return;
    }
    if (f.type === "number") {
      payload[f.key] = Number(raw);
    } else if (f.type === "datetime-local") {
      payload[f.key] = new Date(raw).toISOString();
    } else if (f.type === "date") {
      payload[f.key] = new Date(`${raw}T00:00:00`).toISOString();
    } else {
      payload[f.key] = raw;
    }
  });
  return payload;
}

function RecordDialog({ open, mode, row, idKey, fields, onClose, onCreate, onUpdate, onSuccess }) {
  const [form, setForm] = useState(() => buildInitialForm(fields, row));
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    const payload = buildPayload(fields, form, { allowNullDates: mode === "edit" });

    if (mode === "create" && fields.some((f) => f.required && !form[f.key]?.trim())) {
      setErr("Please fill all required fields.");
      setSaving(false);
      return;
    }

    if (
      mode === "create" &&
      fields.some(
        (f) =>
          f.key === "intermediary_product_id" ||
          f.key === "final_product_id" ||
          f.key === "intermediary_waste" ||
          f.key === "final_waste"
      )
    ) {
      const intermediaryId = payload.intermediary_product_id ?? payload.intermediary_waste;
      const finalId = payload.final_product_id ?? payload.final_waste;
      if (!intermediaryId && !finalId) {
        setErr("Link waste to an intermediary or final product.");
        setSaving(false);
        return;
      }
      if (!payload.intermediary_product_id) delete payload.intermediary_product_id;
      if (!payload.final_product_id) delete payload.final_product_id;
      if (!payload.intermediary_waste) delete payload.intermediary_waste;
      if (!payload.final_waste) delete payload.final_waste;
    }

    try {
      if (mode === "create") {
        await onCreate(payload);
      } else {
        await onUpdate(row[idKey], payload);
      }
      await onSuccess();
    } catch (ex) {
      setErr(getApiErrorMessage(ex, mode === "create" ? "Create failed" : "Update failed"));
    } finally {
      setSaving(false);
    }
  }

  const entityLabel = fields.find((f) => f.entityLabel)?.entityLabel;
  const title = mode === "create" ? `Add ${entityLabel || "record"}` : "Edit record";

  return (
    <AppDialog open={open} onOpenChange={onClose} title={title}>
      <form onSubmit={handleSubmit} className="space-y-4">
        {fields.map((f) =>
          f.type === "select" ? (
            <SelectField
              key={f.key}
              label={f.label}
              value={form[f.key]}
              onValueChange={(v) => setForm((p) => ({ ...p, [f.key]: v }))}
              placeholder={f.placeholder || "Select…"}
              options={f.options || []}
              required={f.required}
            />
          ) : (
            <FormField
              key={f.key}
              label={f.label}
              id={`prod_${mode}_${f.key}`}
              type={f.type || "text"}
              step={f.type === "number" ? "any" : undefined}
              value={form[f.key]}
              onChange={(e) => setForm((p) => ({ ...p, [f.key]: e.target.value }))}
              required={f.required}
            />
          )
        )}
        {err && (
          <Alert variant="destructive">
            <AlertDescription>{err}</AlertDescription>
          </Alert>
        )}
        <Button type="submit" disabled={saving}>
          {saving ? "Saving…" : mode === "create" ? "Create" : "Save"}
        </Button>
      </form>
    </AppDialog>
  );
}
