/** Short UUID for table display. */
export function shortId(value) {
  if (!value) return "—";
  const s = String(value);
  return s.length > 8 ? `${s.slice(0, 8)}…` : s;
}

/** Format ISO datetime for tables. */
export function formatDateTime(value) {
  if (!value) return "—";
  try {
    return new Date(value).toLocaleString();
  } catch {
    return String(value);
  }
}

/** Compact currency for KPI cards and chart tooltips. */
export function formatCurrency(value, currency = "USD") {
  if (value == null || Number.isNaN(Number(value))) return "—";
  return new Intl.NumberFormat(undefined, {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(Number(value));
}

/** Compact number for counts and quantities. */
export function formatNumber(value, options = {}) {
  if (value == null || Number.isNaN(Number(value))) return "—";
  return new Intl.NumberFormat(undefined, options).format(Number(value));
}

/** Short label for chart period buckets (ISO date strings). */
export function formatPeriod(value) {
  if (!value) return "—";
  try {
    return new Date(value).toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  } catch {
    return String(value);
  }
}
