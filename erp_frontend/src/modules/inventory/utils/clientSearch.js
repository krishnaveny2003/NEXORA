function includesQuery(value, query) {
  if (value == null) return false;
  return String(value).toLowerCase().includes(query);
}

/** Filter stock lots by search query. */
export function filterInventoryLots(items, query) {
  const q = query?.trim().toLowerCase();
  if (!q) return items || [];
  return (items || []).filter(
    (row) =>
      includesQuery(row.raw_material_id, q) ||
      includesQuery(row.raw_material, q) ||
      includesQuery(row.id, q) ||
      includesQuery(row.status, q) ||
      includesQuery(row.quantity, q) ||
      includesQuery(row.entry_date, q) ||
      includesQuery(row.exit_date, q) ||
      includesQuery(row.expiration_date, q)
  );
}

/** Filter history rows by search query. */
export function filterInventoryHistory(rows, query) {
  const q = query?.trim().toLowerCase();
  if (!q) return rows || [];
  return (rows || []).filter(
    (row) =>
      includesQuery(row.log_inventory_id, q) ||
      includesQuery(row.inventory_id, q) ||
      includesQuery(row.exit_quantity, q) ||
      includesQuery(row.current_quantity, q) ||
      includesQuery(row.previous_quantity, q) ||
      includesQuery(row.occurred_at, q) ||
      includesQuery(row.exit_quantity_date, q)
  );
}

/** Parse a YYYY-MM-DD string as start-of-day (00:00:00 local time). */
function startOfDay(dateStr) {
  const [y, m, d] = dateStr.split("-").map(Number);
  return new Date(y, m - 1, d).getTime();
}

/** Parse a YYYY-MM-DD string as end-of-day (23:59:59.999 local time). */
function endOfDay(dateStr) {
  const [y, m, d] = dateStr.split("-").map(Number);
  return new Date(y, m - 1, d, 23, 59, 59, 999).getTime();
}

/** Filter stock lots by entry date range. */
export function filterInventoryLotsByDates(items, startDate, endDate) {
  let rows = items || [];
  if (startDate) {
    const startMs = startOfDay(startDate);
    rows = rows.filter((r) => r.entry_date && new Date(r.entry_date).getTime() >= startMs);
  }
  if (endDate) {
    const endMs = endOfDay(endDate);
    rows = rows.filter((r) => r.entry_date && new Date(r.entry_date).getTime() <= endMs);
  }
  return rows;
}

/** Filter history rows by occurred_at (legacy exit_quantity_date) range. */
export function filterInventoryHistoryByDates(rows, startDate, endDate) {
  let result = rows || [];
  const tsOf = (r) => r.occurred_at || r.exit_quantity_date;
  if (startDate) {
    const startMs = startOfDay(startDate);
    result = result.filter((r) => tsOf(r) && new Date(tsOf(r)).getTime() >= startMs);
  }
  if (endDate) {
    const endMs = endOfDay(endDate);
    result = result.filter((r) => tsOf(r) && new Date(tsOf(r)).getTime() <= endMs);
  }
  return result;
}
