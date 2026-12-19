import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { ArrowLeft } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/shared/components/ui/alert";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { Loader } from "@/shared/components/Loader/Loader";
import { formatDateTime, shortId } from "@/shared/utils/format";

const HIDDEN_KEYS = new Set(["password", "hashed_password", "access_token", "token"]);

/** Humanize API field keys for display. */
export function humanizeKey(key) {
  return String(key)
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

/** Format a detail value for a clean read-only view. */
export function formatDetailValue(key, value) {
  if (value == null || value === "") return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") {
    try {
      return JSON.stringify(value, null, 2);
    } catch {
      return String(value);
    }
  }
  const lower = String(key).toLowerCase();
  if (lower.includes("date") || lower.endsWith("_at") || lower === "received_at") {
    const asDate = formatDateTime(value);
    if (asDate !== "—") return asDate;
  }
  if (lower.endsWith("_id") || lower.includes("uuid")) {
    return String(value);
  }
  return String(value);
}

/**
 * Clean dedicated record view.
 * @param {{ title: string, subtitle?: string, backTo: string, backLabel?: string, loading?: boolean, error?: string|null, record?: object|null, fields?: Array<{key:string,label?:string,format?:(v:any,record:object)=>any}>, actions?: React.ReactNode }} props
 */
export function RecordDetailPage({
  title,
  subtitle,
  backTo,
  backLabel,
  loading,
  error,
  record,
  fields,
  actions,
}) {
  const { t } = useTranslation();

  if (loading) {
    return <Loader label={t("common.loading")} />;
  }

  const entries =
    fields?.length
      ? fields.map((f) => ({
          key: f.key,
          label: f.label || humanizeKey(f.key),
          value: f.format
            ? f.format(record?.[f.key], record)
            : formatDetailValue(f.key, record?.[f.key]),
        }))
      : Object.entries(record || {})
          .filter(([key]) => !HIDDEN_KEYS.has(key))
          .map(([key, value]) => ({
            key,
            label: humanizeKey(key),
            value: formatDetailValue(key, value),
          }));

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-2">
          <Button asChild variant="ghost" size="sm" className="-ml-2">
            <Link to={backTo}>
              <ArrowLeft className="mr-1 h-4 w-4" />
              {backLabel || t("common.back")}
            </Link>
          </Button>
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
            {subtitle ? <p className="text-sm text-muted-foreground">{subtitle}</p> : null}
          </div>
        </div>
        {actions ? <div className="flex flex-wrap gap-2">{actions}</div> : null}
      </div>

      {error ? (
        <Alert variant="destructive">
          <AlertTitle>{t("common.error")}</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}

      {!error && !record ? (
        <Alert>
          <AlertTitle>{t("common.nothingHere")}</AlertTitle>
          <AlertDescription>{t("common.recordNotFound")}</AlertDescription>
        </Alert>
      ) : null}

      {record ? (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">{t("common.details")}</CardTitle>
          </CardHeader>
          <CardContent>
            <dl className="divide-y divide-border/70">
              {entries.map((item) => (
                <div
                  key={item.key}
                  className="grid gap-1 py-3 sm:grid-cols-[12rem_1fr] sm:gap-4"
                >
                  <dt className="text-sm font-medium text-muted-foreground">{item.label}</dt>
                  <dd className="break-words text-sm whitespace-pre-wrap">{item.value}</dd>
                </div>
              ))}
            </dl>
          </CardContent>
        </Card>
      ) : null}

      {record ? (
        <p className="text-xs text-muted-foreground">
          {t("common.recordId")}: {shortId(record.id || record.operation_id || record.notification_id || "—")}
        </p>
      ) : null}
    </div>
  );
}
