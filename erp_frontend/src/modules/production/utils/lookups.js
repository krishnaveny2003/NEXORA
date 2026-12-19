import { shortId } from "@/shared/utils/format";

const SELECTABLE_LOT_STATUSES = new Set(["released", "in_use"]);

/** Build select options from raw materials list. */
export function rawMaterialOptions(materials) {
  return (materials || []).map((m) => ({
    value: m.raw_material_id,
    label: m.raw_material_label || m.raw_material_name || shortId(m.raw_material_id),
  }));
}

/**
 * Build select options from inventory lots.
 * Only released / in_use lots are selectable by default.
 * @param {Array} lots
 * @param {(id: string) => string} [getMaterialName]
 * @param {{ selectableOnly?: boolean }} [opts]
 */
export function inventoryLotOptions(lots, getMaterialName, opts = {}) {
  const { selectableOnly = true } = opts;
  const nameOf = getMaterialName || ((id) => shortId(id));
  return (lots || [])
    .filter((lot) => !selectableOnly || SELECTABLE_LOT_STATUSES.has(lot.status))
    .map((lot) => {
      const matId = lot.raw_material_id || lot.raw_material;
      return {
        value: lot.id,
        label: `${nameOf(matId)} · ${lot.status} · qty ${lot.quantity}`,
        disabled: !SELECTABLE_LOT_STATUSES.has(lot.status),
      };
    });
}

/** Build select options from intermediary products. */
export function intermediaryOptions(rows) {
  return (rows || []).map((r) => ({
    value: r.intermediary_product_id,
    label: `${shortId(r.intermediary_product_id)} · qty ${r.intermediary_product_quantity}`,
  }));
}

/** Build select options from final products. */
export function finalProductOptions(rows) {
  return (rows || []).map((r) => ({
    value: r.final_product_id,
    label: `${shortId(r.final_product_id)} · qty ${r.final_product_quantity}`,
  }));
}
