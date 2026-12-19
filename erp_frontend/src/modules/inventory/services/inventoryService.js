import { inventoryApi } from "@/shared/services/axios";
import { downloadBlob, todayStr } from "@/shared/utils/downloadBlob";
import { unwrapList, unwrapPaginated } from "@/shared/utils/unwrapList";

/** GET /inventory — list lots. */
export async function fetchInventory(params = {}) {
  const { paginated = false, skip = 0, limit = 1000, ...rest } = params;
  const { data } = await inventoryApi.get("/inventory", { params: { skip, limit, ...rest } });
  return paginated ? unwrapPaginated(data) : unwrapList(data);
}

/** GET /inventory/{id} */
export async function fetchInventoryById(id) {
  const { data } = await inventoryApi.get(`/inventory/${id}`);
  return data;
}

/** GET /inventory/history — list movement log. */
export async function fetchInventoryHistory(params = {}) {
  const { paginated = false, skip = 0, limit = 1000, ...rest } = params;
  const { data } = await inventoryApi.get("/inventory/history", { params: { skip, limit, ...rest } });
  return paginated ? unwrapPaginated(data) : unwrapList(data);
}

/**
 * POST /inventory — create lot.
 * @param {{ raw_material_id: string, quantity: number, entry_date?: string, exit_date?: string, expiration_date?: string, status?: string }} payload
 */
export async function createInventory(payload) {
  const { data } = await inventoryApi.post("/inventory", payload);
  return data;
}

/**
 * PUT /inventory/{id} — update lot (partial body).
 * @param {string} id inventory lot UUID
 */
export async function updateInventory(id, payload) {
  const { data } = await inventoryApi.put(`/inventory/${id}`, payload);
  return data;
}

export async function deleteInventory(id) {
  await inventoryApi.delete(`/inventory/${id}`);
}

export async function createInventoryHistory(payload) {
  const { data } = await inventoryApi.post("/inventory/history", payload);
  return data;
}

export async function updateInventoryHistory(logId, payload) {
  const { data } = await inventoryApi.put(`/inventory/history/${logId}`, payload);
  return data;
}

export async function deleteInventoryHistory(logId) {
  await inventoryApi.delete(`/inventory/history/${logId}`);
}

// —— Date filters ——

export async function fetchInventoryByEntryDate({ start_date, end_date } = {}) {
  const { data } = await inventoryApi.get("/inventory/filter/by-entry-date", {
    params: { start_date, end_date },
  });
  return unwrapList(data);
}

export async function fetchInventoryHistoryByExitDate({ start_date, end_date } = {}) {
  const { data } = await inventoryApi.get("/inventory/history/filter/by-exit-date", {
    params: { start_date, end_date },
  });
  return unwrapList(data);
}

// —— Exports ——

export async function exportInventoryExcel() {
  await downloadBlob(inventoryApi, "/export/inventory", `inventory-lots-${todayStr()}.xlsx`);
}

export async function exportInventoryHistoryExcel() {
  await downloadBlob(inventoryApi, "/export/inventory/history", `inventory-history-${todayStr()}.xlsx`);
}

export async function downloadInventoryLotPdf(inventoryId) {
  await downloadBlob(inventoryApi, `/pdf/inventory/${inventoryId}`, `lot-label-${inventoryId.slice(0, 8)}.pdf`);
}

/**
 * GET /notifications — list validation inbox.
 * @param {{ status?: string, skip?: number, limit?: number, paginated?: boolean }} params
 */
export async function fetchNotifications(params = {}) {
  const { paginated = false, skip = 0, limit = 1000, ...rest } = params;
  const query = { skip, limit, ...rest };
  if (query.status === "all") delete query.status;
  const { data } = await inventoryApi.get("/notifications", { params: query });
  return paginated ? unwrapPaginated(data) : unwrapList(data);
}

/**
 * POST /notifications/{id}/approve — create inventory lot.
 * @param {string} notificationId
 * @param {{ quantity_accepted: number, expiration_date?: string, entry_date?: string, inventory_status?: string }} payload
 */
export async function approveNotification(notificationId, payload) {
  const { data } = await inventoryApi.post(`/notifications/${notificationId}/approve`, payload);
  return data;
}

/**
 * POST /notifications/{id}/reject
 * @param {string} notificationId
 * @param {{ reason: string }} payload
 */
export async function rejectNotification(notificationId, payload) {
  const { data } = await inventoryApi.post(`/notifications/${notificationId}/reject`, payload);
  return data;
}
