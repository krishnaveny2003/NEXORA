/** Format signed percent for KPI deltas (e.g. +12.3%). */
export function formatPercent(value, { digits = 1, signed = false } = {}) {
  if (value == null || Number.isNaN(Number(value))) return "—";
  const n = Number(value);
  const body = `${Math.abs(n).toFixed(digits)}%`;
  if (!signed) return body;
  if (n > 0) return `+${body}`;
  if (n < 0) return `−${body}`;
  return body;
}

/** Compact ratio 0–1 as percent. */
export function formatRatioAsPercent(ratio, digits = 1) {
  if (ratio == null || Number.isNaN(Number(ratio))) return "—";
  return formatPercent(Number(ratio) * 100, { digits, signed: false });
}

/** Plain-language label for how tightly sales and purchases move together. */
export function spendSalesLinkLabel(pearsonR) {
  if (pearsonR == null || Number.isNaN(Number(pearsonR))) {
    return { title: "Not enough history", detail: "Need a few more months of data" };
  }
  const r = Number(pearsonR);
  if (r >= 0.7) {
    return { title: "Move together", detail: "When sales rise, purchases tend to rise too" };
  }
  if (r >= 0.4) {
    return { title: "Somewhat linked", detail: "Sales and purchases often move in the same direction" };
  }
  if (r > -0.4) {
    return { title: "Mostly independent", detail: "Sales and purchases do not closely follow each other" };
  }
  return { title: "Move apart", detail: "Sales and purchases often go in opposite directions" };
}

/** Plain-language risk from top-3 share of revenue or spend. */
export function focusRiskLabel(top3SharePct) {
  if (top3SharePct == null || Number.isNaN(Number(top3SharePct))) {
    return { title: "—", detail: "No data yet" };
  }
  const s = Number(top3SharePct);
  if (s >= 70) {
    return { title: "High focus", detail: "Most of the total comes from just a few items" };
  }
  if (s >= 40) {
    return { title: "Moderate focus", detail: "A handful of items drive a large share" };
  }
  return { title: "Well spread", detail: "Value is spread across many items" };
}
