const KEY = "erp_dashboard_filters";

const DEFAULTS = {
  granularity: "month",
};

/** Per-role saved dashboard filters (localStorage). */
export function loadDashboardFilters(user) {
  try {
    const raw = localStorage.getItem(KEY);
    const all = raw ? JSON.parse(raw) : {};
    const roleKey = `${user?.department || "any"}:${user?.role || "any"}`;
    return { ...DEFAULTS, ...(all[roleKey] || {}) };
  } catch {
    return { ...DEFAULTS };
  }
}

export function saveDashboardFilters(user, filters) {
  try {
    const raw = localStorage.getItem(KEY);
    const all = raw ? JSON.parse(raw) : {};
    const roleKey = `${user?.department || "any"}:${user?.role || "any"}`;
    all[roleKey] = { ...DEFAULTS, ...filters };
    localStorage.setItem(KEY, JSON.stringify(all));
  } catch {
    /* ignore */
  }
}
