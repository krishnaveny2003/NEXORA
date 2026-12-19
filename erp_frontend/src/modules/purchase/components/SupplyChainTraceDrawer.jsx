import { useEffect, useState } from "react";
import {
  fetchSupplyChainByInventory,
  fetchSupplyChainTrace,
} from "@/modules/dashboard/services/analyticsService";
import { AppDialog } from "@/shared/components/AppDialog/AppDialog";
import { Badge } from "@/shared/components/ui/badge";
import { Separator } from "@/shared/components/ui/separator";
import { ArrowDown, Box, Factory, Package, ShoppingCart } from "lucide-react";

function fmt(val) {
  if (val == null || val === "") return "—";
  return String(val);
}

function fmtDate(val) {
  if (!val) return "—";
  return new Date(val).toLocaleDateString(undefined, { dateStyle: "medium" });
}

function fmtNum(val, decimals = 2) {
  if (val == null) return "—";
  return Number(val).toLocaleString(undefined, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

const statusVariant = {
  pending: "secondary",
  confirmed: "default",
  received: "outline",
  paid: "default",
  cancelled: "destructive",
};

function NodeCard({ icon: Icon, label, children }) {
  return (
    <div className="rounded-lg border bg-card p-3 shadow-sm">
      <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
        <Icon className="h-3.5 w-3.5" />
        {label}
      </div>
      <div className="space-y-1 text-sm">{children}</div>
    </div>
  );
}

function Row({ label, value }) {
  return (
    <div className="flex items-baseline justify-between gap-4">
      <span className="shrink-0 text-muted-foreground">{label}</span>
      <span className="truncate font-medium">{value}</span>
    </div>
  );
}

function ChainNode({ link }) {
  const providerName = [link.provider_first_name, link.provider_last_name]
    .filter(Boolean)
    .join(" ") || link.provider_company || "—";

  return (
    <div className="space-y-2">
      {/* Purchase */}
      <NodeCard icon={ShoppingCart} label="Purchase">
        <Row label="Provider" value={providerName} />
        <Row label="Qty" value={fmtNum(link.purchase_quantity, 2)} />
        <Row label="Unit price" value={link.purchase_unit_price != null ? `${fmtNum(link.purchase_unit_price, 2)} DZD` : "—"} />
        <Row label="Status" value={
          <Badge variant={statusVariant[link.purchase_status] ?? "secondary"} className="capitalize text-xs">
            {fmt(link.purchase_status)}
          </Badge>
        } />
        <Row label="Date" value={fmtDate(link.purchase_date)} />
      </NodeCard>

      {/* Inventory lot */}
      {link.inventory_id && (
        <>
          <div className="flex justify-center">
            <ArrowDown className="h-4 w-4 text-muted-foreground" />
          </div>
          <NodeCard icon={Box} label="Inventory lot">
            <Row label="Lot ID" value={fmt(link.inventory_id).slice(0, 8) + "…"} />
            <Row label="Qty" value={fmtNum(link.inventory_quantity, 2)} />
            <Row label="Status" value={fmt(link.inventory_status)} />
            <Row label="Entry" value={fmtDate(link.inventory_entry)} />
            <Row label="Expires" value={fmtDate(link.lot_expiry)} />
          </NodeCard>
        </>
      )}

      {/* Production */}
      {(link.intermediary_product_id || link.final_product_id) && (
        <>
          <div className="flex justify-center">
            <ArrowDown className="h-4 w-4 text-muted-foreground" />
          </div>
          <NodeCard icon={Factory} label="Production">
            {link.intermediary_product_id && (
              <Row label="Work in progress" value={fmt(link.intermediary_product_id).slice(0, 8) + "…"} />
            )}
            {link.final_product_id && (
              <Row label="Final product" value={fmt(link.final_product_id).slice(0, 8) + "…"} />
            )}
          </NodeCard>
        </>
      )}
    </div>
  );
}

export function SupplyChainTraceDrawer({ operationId, inventoryId, onClose }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const open = !!(operationId || inventoryId);

  useEffect(() => {
    if (!operationId && !inventoryId) return;
    setLoading(true);
    setError(null);
    const request = inventoryId
      ? fetchSupplyChainByInventory(inventoryId)
      : fetchSupplyChainTrace(operationId);
    request
      .then(setData)
      .catch(() => setError("Could not load supply chain data."))
      .finally(() => setLoading(false));
  }, [operationId, inventoryId]);

  const chain = data?.chain ?? [];
  const material = chain[0]?.raw_material_name
    ?? operationId?.slice(0, 8)
    ?? inventoryId?.slice(0, 8);

  return (
    <AppDialog
      open={open}
      onOpenChange={(isOpen) => { if (!isOpen) onClose(); }}
      title={
        <span className="flex items-center gap-2">
          <Package className="h-4 w-4 text-primary" />
          Supply chain trace
        </span>
      }
      description={material ? `Raw material: ${material}` : undefined}
      className="max-h-[85vh] max-w-lg overflow-y-auto"
    >
      {loading && (
        <p className="py-8 text-center text-sm text-muted-foreground">Loading…</p>
      )}
      {error && (
        <p className="py-4 text-center text-sm text-destructive">{error}</p>
      )}
      {!loading && !error && chain.length === 0 && (
        <p className="py-8 text-center text-sm text-muted-foreground">
          No supply chain data for this lot yet.
        </p>
      )}
      {!loading && chain.length > 0 && (
        <div className="space-y-6 pt-2">
          {chain.map((link, i) => (
            <div key={i}>
              {i > 0 && <Separator className="mb-6" />}
              <ChainNode link={link} />
            </div>
          ))}
        </div>
      )}
    </AppDialog>
  );
}
