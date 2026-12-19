/** Case-insensitive match on a string field. */
function includesQuery(value, query) {
  if (value == null) {
    return false;
  }
  return String(value).toLowerCase().includes(query);
}

/** Filter raw materials by search query. */
export function filterMaterialsClient(materials, query) {
  const q = query?.trim().toLowerCase();
  if (!q) {
    return materials;
  }
  return (materials || []).filter(
    (m) =>
      includesQuery(m.raw_material_name, q) ||
      includesQuery(m.raw_material_label, q)
  );
}

/** Filter providers by name, company, or email. */
export function filterProvidersClient(providers, query) {
  const q = query?.trim().toLowerCase();
  if (!q) {
    return providers;
  }
  return (providers || []).filter(
    (p) =>
      includesQuery(p.first_name, q) ||
      includesQuery(p.last_name, q) ||
      includesQuery(p.company_name, q) ||
      includesQuery(p.email, q)
  );
}

/** Filter purchases by status, dates, material, provider, and text. */
export function filterPurchases(purchases, filters, materialMap, providerMap) {
  let rows = purchases || [];

  if (filters.status && filters.status !== "all") {
    rows = rows.filter((p) => p.status === filters.status);
  }
  if (filters.rawMaterialId && filters.rawMaterialId !== "all") {
    rows = rows.filter(
      (p) => (p.raw_material_id || p.raw_material) === filters.rawMaterialId
    );
  }
  if (filters.providerId && filters.providerId !== "all") {
    rows = rows.filter((p) => (p.provider_id || p.provider) === filters.providerId);
  }
  if (filters.startDate) {
    const startMs = new Date(filters.startDate).getTime();
    rows = rows.filter((p) => p.created_at && new Date(p.created_at).getTime() >= startMs);
  }
  if (filters.endDate) {
    const endMs = new Date(filters.endDate).getTime();
    rows = rows.filter((p) => p.created_at && new Date(p.created_at).getTime() <= endMs);
  }
  if (filters.text?.trim()) {
    rows = filterPurchasesByText(rows, filters.text, materialMap, providerMap);
  }

  return rows;
}

/** Text search on purchase operations. */
export function filterPurchasesByText(purchases, query, materialMap, providerMap) {
  const q = query?.trim().toLowerCase();
  if (!q) {
    return purchases;
  }
  return (purchases || []).filter((p) => {
    const material = materialMap.get(p.raw_material_id || p.raw_material) || "";
    const provider = providerMap.get(p.provider_id || p.provider) || "";
    return (
      includesQuery(material, q) ||
      includesQuery(provider, q) ||
      includesQuery(p.status, q) ||
      includesQuery(p.operation_id, q) ||
      includesQuery(p.notes, q) ||
      includesQuery(p.quantity, q) ||
      includesQuery(p.unit_price, q)
    );
  });
}
