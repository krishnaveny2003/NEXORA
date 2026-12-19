import { purchaseApi } from "@/shared/services/axios";
import { parseNdjson } from "@/modules/purchase/utils/ndjson";
import { downloadBlob, todayStr } from "@/shared/utils/downloadBlob";
import { unwrapList, unwrapPaginated } from "@/shared/utils/unwrapList";

// —— Raw materials ——

/**
 * GET /raw-materials — list (paginated).
 * @param {{ skip?: number, limit?: number, paginated?: boolean }} params
 * @returns {Promise<Array| { items: Array, total: number, skip: number, limit: number }>}
 */
export async function fetchRawMaterials(params = {}) {
  const { paginated = false, skip = 0, limit = 1000, ...rest } = params;
  const { data } = await purchaseApi.get("/raw-materials", { params: { skip, limit, ...rest } });
  return paginated ? unwrapPaginated(data) : unwrapList(data);
}

/** GET /raw-materials/{id} */
export async function fetchRawMaterialById(id) {
  const { data } = await purchaseApi.get(`/raw-materials/${id}`);
  return data;
}

/** Search raw materials by query. */
export async function searchRawMaterials(query) {
  const { data } = await purchaseApi.get("/raw-materials/search", { params: { q: query } });
  return unwrapList(data);
}

/**
 * POST /raw-materials
 * @param {{ raw_material_label: string, raw_material_name: string, expiration_date?: string|null }} payload
 */
export async function createRawMaterial(payload) {
  const { data } = await purchaseApi.post("/raw-materials", payload);
  return data;
}

/**
 * PUT /raw-materials/{id}
 * @param {string} id raw_material_id
 * @param {object} payload partial label, name, expiration_date (null clears)
 */
export async function updateRawMaterial(id, payload) {
  const { data } = await purchaseApi.put(`/raw-materials/${id}`, payload);
  return data;
}

export async function deleteRawMaterial(id) {
  await purchaseApi.delete(`/raw-materials/${id}`);
}

// —— Providers ——

export async function fetchProviders(params = {}) {
  const { paginated = false, skip = 0, limit = 1000, ...rest } = params;
  const { data } = await purchaseApi.get("/providers", { params: { skip, limit, ...rest } });
  return paginated ? unwrapPaginated(data) : unwrapList(data);
}

/** GET /providers/{id} */
export async function fetchProviderById(id) {
  const { data } = await purchaseApi.get(`/providers/${id}`);
  return data;
}

/** Search providers by query. */
export async function searchProviders(query) {
  const { data } = await purchaseApi.get("/providers/search", { params: { q: query } });
  return unwrapList(data);
}

export async function createProvider(payload) {
  const { data } = await purchaseApi.post("/providers", payload);
  return data;
}

export async function updateProvider(id, payload) {
  const { data } = await purchaseApi.put(`/providers/${id}`, payload);
  return data;
}

export async function deleteProvider(id) {
  await purchaseApi.delete(`/providers/${id}`);
}

// —— Purchasers ——

export async function fetchPurchasers(params = {}) {
  const { paginated = false, skip = 0, limit = 1000, ...rest } = params;
  const { data } = await purchaseApi.get("/purchasers", { params: { skip, limit, ...rest } });
  return paginated ? unwrapPaginated(data) : unwrapList(data);
}

export async function createPurchaser(payload) {
  const { data } = await purchaseApi.post("/purchasers", payload);
  return data;
}

export async function updatePurchaser(id, payload) {
  const { data } = await purchaseApi.put(`/purchasers/${id}`, payload);
  return data;
}

export async function deletePurchaser(id) {
  await purchaseApi.delete(`/purchasers/${id}`);
}

// —— Purchasing ——

/**
 * GET /purchasing — list operations.
 * @param {{ status?: string, skip?: number, limit?: number, paginated?: boolean }} params
 */
export async function fetchPurchases(params = {}) {
  const { paginated = false, skip = 0, limit = 1000, ...rest } = params;
  const { data } = await purchaseApi.get("/purchasing", { params: { skip, limit, ...rest } });
  return paginated ? unwrapPaginated(data) : unwrapList(data);
}

/**
 * GET /purchasing/{id} — single operation.
 * @param {string} operationId
 */
export async function fetchPurchaseById(operationId) {
  const { data } = await purchaseApi.get(`/purchasing/${operationId}`);
  return data;
}

/**
 * GET /purchasing/filter/by-date — NDJSON stream by created_at.
 * @param {{ start_date?: string, end_date?: string }} range ISO-8601
 */
export async function fetchPurchasesByDate({ start_date, end_date }) {
  const { data } = await purchaseApi.get("/purchasing/filter/by-date", {
    params: { start_date, end_date },
    responseType: "text",
  });
  return parseNdjson(data);
}

/**
 * GET /purchasing/outbox — integration outbox rows.
 * @param {{ status?: string, skip?: number, limit?: number }} params
 */
export async function fetchPurchasingOutbox(params = {}) {
  const { skip = 0, limit = 1000, ...rest } = params;
  const { data } = await purchaseApi.get("/purchasing/outbox", { params: { skip, limit, ...rest } });
  return unwrapPaginated(data);
}

/**
 * POST /purchasing — create (status pending).
 * @param {{ raw_material_id: string, provider_id: string, purchaser_id: string, quantity: number, unit_price: number, notes?: string|null, expiration_date?: string|null }} payload
 */
export async function createPurchase(payload) {
  const { data } = await purchaseApi.post("/purchasing", payload);
  return data;
}

/**
 * PUT /purchasing/{id} — update (pending only).
 * @param {string} id operation_id
 * @param {object} payload partial fields; expiration_date null clears
 */
export async function updatePurchase(id, payload) {
  const { data } = await purchaseApi.put(`/purchasing/${id}`, payload);
  return data;
}

/**
 * PATCH /purchasing/{id}/status — lifecycle transition.
 * @param {string} id operation_id
 * @param {string} status pending|confirmed|received|paid|cancelled
 */
export async function updatePurchaseStatus(id, status) {
  const { data } = await purchaseApi.patch(`/purchasing/${id}/status`, { status });
  return data;
}

/**
 * POST /purchasing/{id}/retry-inventory-notify — retry failed inventory notify.
 * @param {string} operationId
 */
export async function retryInventoryNotify(operationId) {
  const { data } = await purchaseApi.post(`/purchasing/${operationId}/retry-inventory-notify`);
  return data;
}

/** DELETE /purchasing/{id} — pending or cancelled only. */
export async function deletePurchase(id) {
  await purchaseApi.delete(`/purchasing/${id}`);
}

// —— Exports ——

export async function exportRawMaterialsExcel() {
  await downloadBlob(purchaseApi, "/export/raw-materials", `raw-materials-${todayStr()}.xlsx`);
}

export async function exportProvidersExcel() {
  await downloadBlob(purchaseApi, "/export/providers", `providers-${todayStr()}.xlsx`);
}

export async function exportPurchasesExcel() {
  await downloadBlob(purchaseApi, "/export/purchases", `purchases-${todayStr()}.xlsx`);
}

export async function downloadPurchasePdf(operationId) {
  await downloadBlob(purchaseApi, `/pdf/purchases/${operationId}`, `purchase-order-${operationId.slice(0, 8)}.pdf`);
}

/** Download raw material label PDF (name, expiration, barcode). */
export async function downloadRawMaterialPdf(rawMaterialId, materialName) {
  const safeName = (materialName || "material").replace(/\s+/g, "-").slice(0, 40);
  await downloadBlob(
    purchaseApi,
    `/pdf/raw-materials/${rawMaterialId}`,
    `raw-material-${safeName}.pdf`
  );
}
