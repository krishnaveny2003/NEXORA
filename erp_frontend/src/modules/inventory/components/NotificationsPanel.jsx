import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { approveNotification, fetchNotifications, rejectNotification } from "@/modules/inventory/services/inventoryService";
import { INVENTORY_STATUSES } from "@/modules/inventory/constants/inventoryStatuses";
import { useRawMaterialLookup } from "@/shared/hooks/useRawMaterialLookup";
import { getApiErrorMessage } from "@/shared/utils/apiError";
import { formatDateTime, shortId } from "@/shared/utils/format";
import { EmptyDataNotice } from "@/shared/components/EmptyState/EmptyDataNotice";
import { AppDialog } from "@/shared/components/AppDialog/AppDialog";
import { FormField } from "@/shared/components/Form/FormField";
import { SelectField } from "@/shared/components/Form/SelectField";
import { Badge } from "@/shared/components/ui/badge";
import { Button } from "@/shared/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { Alert, AlertDescription } from "@/shared/components/ui/alert";
import { RefreshCw } from "lucide-react";

function materialIdOf(n) {
  return n.raw_material_id || n.raw_material;
}

export function NotificationsPanel({ canWrite, onRefresh }) {
  const { t } = useTranslation();
  const { getName } = useRawMaterialLookup();
  const [statusFilter, setStatusFilter] = useState("pending_validation");
  const [notifications, setNotifications] = useState([]);
  const [busyId, setBusyId] = useState(null);
  const [approveTarget, setApproveTarget] = useState(null);
  const [rejectTarget, setRejectTarget] = useState(null);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState(null);
  const [refreshing, setRefreshing] = useState(false);

  async function loadInbox() {
    const params = statusFilter === "all" ? {} : { status: statusFilter };
    const inbox = await fetchNotifications(params);
    setNotifications(inbox);
  }

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setRefreshing(true);
      setError(null);
      try {
        const params = statusFilter === "all" ? {} : { status: statusFilter };
        const inbox = await fetchNotifications(params);
        if (!cancelled) setNotifications(inbox);
      } catch (err) {
        if (!cancelled) setError(getApiErrorMessage(err, "Failed to load notifications"));
      } finally {
        if (!cancelled) setRefreshing(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [statusFilter]);

  async function handleRefresh() {
    setRefreshing(true);
    setError(null);
    try {
      await loadInbox();
      if (onRefresh) await onRefresh();
    } catch (err) {
      setError(getApiErrorMessage(err, "Refresh failed"));
    } finally {
      setRefreshing(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle>{t("inventory.inboxTitle")}</CardTitle>
          <Button size="sm" variant="outline" onClick={handleRefresh} disabled={refreshing}>
            <RefreshCw className={`mr-1 h-4 w-4 ${refreshing ? "animate-spin" : ""}`} />
            {t("common.refresh")}
          </Button>
        </div>
        <CardDescription>{t("inventory.inboxDesc")}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        <SelectField
          label={t("common.status")}
          value={statusFilter}
          onValueChange={setStatusFilter}
          options={[
            { value: "pending_validation", label: t("inventory.needsCheck") },
            { value: "approved", label: t("inventory.approved") },
            { value: "rejected", label: t("inventory.rejected") },
            { value: "all", label: t("common.all") },
          ]}
        />
        {message && (
          <Alert>
            <AlertDescription>{message}</AlertDescription>
          </Alert>
        )}
        {error && (
          <Alert variant="destructive">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}
        {!notifications.length && (
          <EmptyDataNotice
            title={t("inventory.noDeliveries")}
            message={
              statusFilter === "pending_validation"
                ? t("inventory.noDeliveriesPending")
                : t("inventory.noDeliveriesFilter")
            }
          />
        )}
        {notifications.map((n) => {
          const busy = busyId === n.notification_id;
          const statusLabel = String(n.status || "").replace(/_/g, " ");
          return (
            <div key={n.notification_id} className="rounded-lg border border-border/80 p-3">
              <div className="mb-2 flex items-center justify-between gap-2">
                <Link
                  to={`/inventory/notifications/${n.notification_id}`}
                  className="text-sm font-medium underline-offset-4 hover:underline"
                >
                  {t("inventory.delivery")} {shortId(n.purchase_operation_id)}
                </Link>
                <Badge variant="outline" className="capitalize">
                  {statusLabel}
                </Badge>
              </div>
              <dl className="grid gap-1 text-sm text-muted-foreground sm:grid-cols-2">
                <div>
                  {t("common.material")}: {getName(materialIdOf(n))}
                </div>
                <div>
                  {t("inventory.qtyClaimed")}: {n.quantity_claimed}
                </div>
                {n.unit_price != null && <div>Unit price: {n.unit_price}</div>}
                {n.provider_id && <div>Provider: {shortId(n.provider_id)}</div>}
                <div>Received: {formatDateTime(n.received_at)}</div>
                {n.expiration_date && <div>Expires: {formatDateTime(n.expiration_date)}</div>}
                {n.purchase_notes && <div className="sm:col-span-2">Notes: {n.purchase_notes}</div>}
                {n.rejection_reason && (
                  <div className="sm:col-span-2">Rejection: {n.rejection_reason}</div>
                )}
              </dl>
              {canWrite && n.status === "pending_validation" && (
                <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                  <Button
                    size="lg"
                    className="min-h-11 flex-1 touch-manipulation"
                    disabled={busy}
                    onClick={() => setApproveTarget(n)}
                  >
                    {t("common.approve")}
                  </Button>
                  <Button
                    size="lg"
                    variant="outline"
                    className="min-h-11 flex-1 touch-manipulation"
                    disabled={busy}
                    onClick={() => setRejectTarget(n)}
                  >
                    {t("common.reject")}
                  </Button>
                </div>
              )}
            </div>
          );
        })}
      </CardContent>

      {approveTarget && (
        <ApproveDialog
          notification={approveTarget}
          onClose={() => setApproveTarget(null)}
          onSuccess={async (msg) => {
            setApproveTarget(null);
            setMessage(msg);
            await loadInbox();
            if (onRefresh) await onRefresh();
          }}
          onError={setError}
        />
      )}

      {rejectTarget && (
        <RejectDialog
          notification={rejectTarget}
          onClose={() => setRejectTarget(null)}
          onSuccess={async (msg) => {
            setRejectTarget(null);
            setBusyId(null);
            setMessage(msg);
            await loadInbox();
            if (onRefresh) await onRefresh();
          }}
          onBusy={setBusyId}
          onError={setError}
        />
      )}
    </Card>
  );
}

function RejectDialog({ notification, onClose, onSuccess, onBusy, onError }) {
  const [reason, setReason] = useState("");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!reason.trim()) {
      setErr("Rejection reason is required.");
      return;
    }
    setSaving(true);
    setErr(null);
    onError(null);
    onBusy(notification.notification_id);
    try {
      await rejectNotification(notification.notification_id, { reason: reason.trim() });
      await onSuccess(`Notification ${shortId(notification.notification_id)} rejected.`);
    } catch (ex) {
      const msg = getApiErrorMessage(ex, "Reject failed");
      setErr(msg);
      onError(msg);
      onBusy(null);
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppDialog open onOpenChange={onClose} title="Reject notification">
      <form onSubmit={handleSubmit} className="space-y-4">
        <FormField
          label="Rejection reason"
          id="reject_reason"
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          required
        />
        {err && (
          <Alert variant="destructive">
            <AlertDescription>{err}</AlertDescription>
          </Alert>
        )}
        <div className="flex gap-2">
          <Button type="button" variant="outline" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" variant="destructive" disabled={saving}>
            {saving ? "Rejecting…" : "Confirm reject"}
          </Button>
        </div>
      </form>
    </AppDialog>
  );
}

function ApproveDialog({ notification, onClose, onSuccess, onError }) {
  const [quantityAccepted, setQuantityAccepted] = useState(
    String(notification.quantity_claimed ?? "")
  );
  const [expiration, setExpiration] = useState(
    notification.expiration_date ? notification.expiration_date.slice(0, 10) : ""
  );
  const [entryDate, setEntryDate] = useState("");
  const [inventoryStatus, setInventoryStatus] = useState("released");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    onError(null);
    const payload = {
      quantity_accepted: Number(quantityAccepted),
      inventory_status: inventoryStatus,
    };
    if (expiration) {
      payload.expiration_date = new Date(expiration).toISOString();
    }
    if (entryDate) {
      payload.entry_date = new Date(entryDate).toISOString();
    }
    try {
      await approveNotification(notification.notification_id, payload);
      await onSuccess(`Notification ${shortId(notification.notification_id)} approved.`);
    } catch (ex) {
      const msg = getApiErrorMessage(ex, "Approval failed");
      setErr(msg);
      onError(msg);
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppDialog open onOpenChange={onClose} title="Approve receipt">
      <form onSubmit={handleSubmit} className="space-y-4">
        <FormField
          label="Quantity accepted"
          id="qty_accepted"
          type="number"
          step="any"
          value={quantityAccepted}
          onChange={(e) => setQuantityAccepted(e.target.value)}
          required
        />
        <FormField
          label="Expiration date"
          id="approve_exp"
          type="date"
          value={expiration}
          onChange={(e) => setExpiration(e.target.value)}
        />
        <FormField
          label="Entry date"
          id="approve_entry"
          type="datetime-local"
          value={entryDate}
          onChange={(e) => setEntryDate(e.target.value)}
        />
        <SelectField
          label="Lot status"
          value={inventoryStatus}
          onValueChange={setInventoryStatus}
          options={INVENTORY_STATUSES}
        />
        {err && (
          <Alert variant="destructive">
            <AlertDescription>{err}</AlertDescription>
          </Alert>
        )}
        <Button type="submit" disabled={saving}>
          {saving ? "Approving…" : "Confirm approve"}
        </Button>
      </form>
    </AppDialog>
  );
}
