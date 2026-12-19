function includesQuery(value, query) {
  if (value == null) return false;
  return String(value).toLowerCase().includes(query);
}

/** Filter products by name, SKU, or price. */
export function filterProducts(products, query) {
  const q = query?.trim().toLowerCase();
  if (!q) return products || [];
  return (products || []).filter(
    (p) =>
      includesQuery(p.product_name, q) ||
      includesQuery(p.sku, q) ||
      includesQuery(p.product_label, q) ||
      includesQuery(p.final_product_id, q) ||
      includesQuery(p.latest_price?.price, q) ||
      includesQuery(p.latest_price?.currency, q)
  );
}

/** Filter sales operations by search query. */
export function filterSales(sales, query, productMap) {
  const q = query?.trim().toLowerCase();
  if (!q) return sales || [];
  return (sales || []).filter((s) => {
    const product = productMap.get(s.product_id) || "";
    return (
      includesQuery(product, q) ||
      includesQuery(s.product_name, q) ||
      includesQuery(s.sku, q) ||
      includesQuery(s.product_label, q) ||
      includesQuery(s.status, q) ||
      includesQuery(s.operation_id, q) ||
      includesQuery(s.quantity, q) ||
      includesQuery(s.price, q) ||
      includesQuery(s.total_price, q) ||
      includesQuery(s.operation_date, q)
    );
  });
}

/** Filter sales by operation date range. */
export function filterSalesByDates(sales, startDate, endDate) {
  let rows = sales || [];
  if (startDate) {
    const startMs = new Date(startDate).getTime();
    rows = rows.filter((s) => s.operation_date && new Date(s.operation_date).getTime() >= startMs);
  }
  if (endDate) {
    const endMs = new Date(endDate).getTime();
    rows = rows.filter((s) => s.operation_date && new Date(s.operation_date).getTime() <= endMs);
  }
  return rows;
}

/** Apply product, date, and text filters to sales. */
export function filterSalesList(sales, filters, productMap) {
  let rows = sales || [];
  if (filters.productId && filters.productId !== "all") {
    rows = rows.filter((s) => s.product_id === filters.productId);
  }
  rows = filterSalesByDates(rows, filters.startDate, filters.endDate);
  if (filters.text?.trim()) {
    rows = filterSales(rows, filters.text, productMap);
  }
  return rows;
}
