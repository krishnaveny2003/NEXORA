/** Build id → label maps for materials and providers. */
export function buildMaterialMap(materials) {
  const map = new Map();
  for (const m of materials || []) {
    map.set(m.raw_material_id, m.raw_material_name || m.raw_material_label);
  }
  return map;
}

export function buildProviderMap(providers) {
  const map = new Map();
  for (const p of providers || []) {
    const name = [p.first_name, p.last_name].filter(Boolean).join(" ");
    const label = p.company_name ? `${name} (${p.company_name})` : name;
    map.set(p.provider_id, label);
  }
  return map;
}

export function buildPurchaserMap(purchasers) {
  const map = new Map();
  for (const p of purchasers || []) {
    map.set(p.purchaser_id, formatUserLabel(p));
  }
  return map;
}

export function formatUserLabel(user) {
  if (!user) {
    return "—";
  }
  const name = [user.first_name, user.last_name].filter(Boolean).join(" ");
  return name || user.username || shortUuid(user.user_id);
}

/** Build user_id → display label map. */
export function buildUserMap(users) {
  const map = new Map();
  for (const user of users || []) {
    map.set(user.user_id, formatUserLabel(user));
  }
  return map;
}

export function shortUuid(id) {
  if (!id) {
    return "—";
  }
  const s = String(id);
  return s.length > 8 ? `${s.slice(0, 8)}…` : s;
}

export function formatDateTime(value) {
  if (!value) {
    return "—";
  }
  return new Date(value).toLocaleString();
}
