import { analyticsApi } from "@/shared/services/axios";

export async function fetchEtlLastRun() {
  const { data } = await analyticsApi.get("/admin/etl/last-run");
  return data;
}

export async function triggerEtlRun({ sync = true, domains = null } = {}) {
  const body = domains ? { domains } : {};
  const { data } = await analyticsApi.post("/admin/etl/run", body, {
    params: { sync },
  });
  return data;
}

export async function fetchDashboardOverview() {
  const { data } = await analyticsApi.get("/dashboard/overview");
  return data;
}

export async function fetchSalesSummary() {
  const { data } = await analyticsApi.get("/sales/summary");
  return data;
}

export async function fetchPurchaseSummary() {
  const { data } = await analyticsApi.get("/purchase/summary");
  return data;
}

export async function fetchInventorySummary() {
  const { data } = await analyticsApi.get("/inventory/summary");
  return data;
}

export async function fetchProductionSummary() {
  const { data } = await analyticsApi.get("/production/summary");
  return data;
}

export async function fetchSalesRevenueTrend(granularity = "month") {
  const { data } = await analyticsApi.get("/reports/sales/revenue-trend", {
    params: { granularity },
  });
  return data;
}

export async function fetchSalesTopProducts(limit = 10) {
  const { data } = await analyticsApi.get("/reports/sales/top-products", {
    params: { limit },
  });
  return data;
}

export async function fetchPurchaseSpendTrend(granularity = "month") {
  const { data } = await analyticsApi.get("/reports/purchase/spend-trend", {
    params: { granularity },
  });
  return data;
}

export async function fetchPurchaseByStatus() {
  const { data } = await analyticsApi.get("/reports/purchase/by-status");
  return data;
}

export async function fetchPurchaseTopProviders(limit = 10) {
  const { data } = await analyticsApi.get("/reports/purchase/top-providers", {
    params: { limit },
  });
  return data;
}

export async function fetchPurchaseTopMaterials(limit = 10) {
  const { data } = await analyticsApi.get("/reports/purchase/top-materials", {
    params: { limit },
  });
  return data;
}

export async function fetchInventoryByStatus() {
  const { data } = await analyticsApi.get("/reports/inventory/by-status");
  return data;
}

export async function fetchInventoryStockByMaterial(limit = 15) {
  const { data } = await analyticsApi.get("/reports/inventory/stock-by-material", {
    params: { limit },
  });
  return data;
}

export async function fetchProductionOutputTrend(granularity = "month") {
  const { data } = await analyticsApi.get("/reports/production/output-trend", {
    params: { granularity },
  });
  return data;
}

export async function fetchProductionCostTrend(granularity = "month") {
  const { data } = await analyticsApi.get("/reports/production/cost-trend", {
    params: { granularity },
  });
  return data;
}

export async function fetchBusinessTrend(granularity = "month") {
  const { data } = await analyticsApi.get("/reports/dashboard/business-trend", {
    params: { granularity },
  });
  return data;
}

export async function fetchSupplyChainList(limit = 50) {
  const { data } = await analyticsApi.get("/reports/supply-chain", { params: { limit } });
  return data;
}

export async function fetchSupplyChainTrace(purchaseOperationId) {
  const { data } = await analyticsApi.get(`/reports/supply-chain/${purchaseOperationId}`);
  return data;
}

export async function fetchSupplyChainByInventory(inventoryId) {
  const { data } = await analyticsApi.get(`/reports/supply-chain/by-inventory/${inventoryId}`);
  return data;
}

export async function fetchReorderAlerts(alertLevel = null) {
  const params = alertLevel ? { alert_level: alertLevel } : {};
  const { data } = await analyticsApi.get("/reports/inventory/reorder-alerts", { params });
  return data;
}

export async function fetchCostDrift(thresholdPct = 10.0) {
  const { data } = await analyticsApi.get("/reports/purchase/cost-drift", {
    params: { threshold_pct: thresholdPct },
  });
  return data;
}

export async function fetchMarginTrend(granularity = "month") {
  const { data } = await analyticsApi.get("/reports/dashboard/margin-trend", {
    params: { granularity },
  });
  return data;
}

export async function fetchSalesGrowth(granularity = "month") {
  const { data } = await analyticsApi.get("/reports/sales/growth", {
    params: { granularity },
  });
  return data;
}

export async function fetchSalesAovTrend(granularity = "month") {
  const { data } = await analyticsApi.get("/reports/sales/aov-trend", {
    params: { granularity },
  });
  return data;
}

export async function fetchSalesProductConcentration() {
  const { data } = await analyticsApi.get("/reports/sales/product-concentration");
  return data;
}

export async function fetchPurchaseGrowth(granularity = "month") {
  const { data } = await analyticsApi.get("/reports/purchase/growth", {
    params: { granularity },
  });
  return data;
}

export async function fetchPurchaseProviderConcentration() {
  const { data } = await analyticsApi.get("/reports/purchase/provider-concentration");
  return data;
}

export async function fetchInventoryCoverage() {
  const { data } = await analyticsApi.get("/reports/inventory/coverage");
  return data;
}

export async function fetchInventoryFillRate() {
  const { data } = await analyticsApi.get("/reports/inventory/fill-rate");
  return data;
}

export async function fetchInventoryExpiryRisk() {
  const { data } = await analyticsApi.get("/reports/inventory/expiry-risk");
  return data;
}

export async function fetchProductionEfficiency(granularity = "month") {
  const { data } = await analyticsApi.get("/reports/production/efficiency", {
    params: { granularity },
  });
  return data;
}

export async function fetchBusinessCorrelation(granularity = "month") {
  const { data } = await analyticsApi.get("/reports/dashboard/correlation", {
    params: { granularity },
  });
  return data;
}
