function includesQuery(value, query) {
  if (value == null) return false;
  return String(value).toLowerCase().includes(query);
}

function filterRows(rows, query, fields) {
  const q = query?.trim().toLowerCase();
  if (!q) return rows || [];
  return (rows || []).filter((row) => fields.some((f) => includesQuery(row[f], q)));
}

/** Filter intermediary products by search query. */
export function filterIntermediaryProducts(rows, query) {
  return filterRows(rows, query, [
    "intermediary_product_id",
    "raw_material_id",
    "raw_material",
    "inventory_id",
    "intermediary_product_quantity",
    "total_cost",
    "unit_cost",
    "unit_cost",
    "producing_cost",
  ]);
}

/** Filter final products by search query. */
export function filterFinalProducts(rows, query) {
  return filterRows(rows, query, [
    "final_product_id",
    "raw_material_id",
    "raw_material",
    "inventory_id",
    "final_product_quantity",
    "total_cost",
    "unit_cost",
    "unit_cost",
    "producing_cost",
  ]);
}

/** Filter waste records by search query. */
export function filterWaste(rows, query) {
  return filterRows(rows, query, [
    "waste_id",
    "intermediary_product_id",
    "final_product_id",
    "intermediary_product_id",
    "intermediary_waste",
    "final_waste",
    "quantity",
    "price",
  ]);
}
