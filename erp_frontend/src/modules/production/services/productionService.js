import { productionApi } from "@/shared/services/axios";
import { downloadBlob, todayStr } from "@/shared/utils/downloadBlob";
import { unwrapList, unwrapPaginated } from "@/shared/utils/unwrapList";

export async function fetchIntermediary(params = {}) {
  const { paginated = false, skip = 0, limit = 1000, ...rest } = params;
  const { data } = await productionApi.get("/intermediary-products", {
    params: { skip, limit, ...rest },
  });
  return paginated ? unwrapPaginated(data) : unwrapList(data);
}

export async function fetchIntermediaryById(id) {
  const { data } = await productionApi.get(`/intermediary-products/${id}`);
  return data;
}

export async function fetchFinalProducts(params = {}) {
  const { paginated = false, skip = 0, limit = 1000, ...rest } = params;
  const { data } = await productionApi.get("/final-products", {
    params: { skip, limit, ...rest },
  });
  return paginated ? unwrapPaginated(data) : unwrapList(data);
}

export async function fetchFinalProductById(id) {
  const { data } = await productionApi.get(`/final-products/${id}`);
  return data;
}

export async function fetchWaste(params = {}) {
  const { paginated = false, skip = 0, limit = 1000, ...rest } = params;
  const { data } = await productionApi.get("/waste", { params: { skip, limit, ...rest } });
  return paginated ? unwrapPaginated(data) : unwrapList(data);
}

export async function fetchWasteById(id) {
  const { data } = await productionApi.get(`/waste/${id}`);
  return data;
}

export async function createIntermediary(payload) {
  const { data } = await productionApi.post("/intermediary-products", payload);
  return data;
}

export async function createFinalProduct(payload) {
  const { data } = await productionApi.post("/final-products", payload);
  return data;
}

export async function createWaste(payload) {
  const { data } = await productionApi.post("/waste", payload);
  return data;
}

export async function updateIntermediary(id, payload) {
  const { data } = await productionApi.put(`/intermediary-products/${id}`, payload);
  return data;
}

export async function deleteIntermediary(id) {
  await productionApi.delete(`/intermediary-products/${id}`);
}

export async function updateFinalProduct(id, payload) {
  const { data } = await productionApi.put(`/final-products/${id}`, payload);
  return data;
}

export async function deleteFinalProduct(id) {
  await productionApi.delete(`/final-products/${id}`);
}

export async function updateWaste(id, payload) {
  const { data } = await productionApi.put(`/waste/${id}`, payload);
  return data;
}

export async function deleteWaste(id) {
  await productionApi.delete(`/waste/${id}`);
}

export async function exportIntermediaryExcel() {
  await downloadBlob(
    productionApi,
    "/export/intermediary-products",
    `intermediary-products-${todayStr()}.xlsx`
  );
}

export async function exportFinalProductsExcel() {
  await downloadBlob(
    productionApi,
    "/export/final-products",
    `final-products-${todayStr()}.xlsx`
  );
}

export async function exportWasteExcel() {
  await downloadBlob(productionApi, "/export/waste", `waste-${todayStr()}.xlsx`);
}
