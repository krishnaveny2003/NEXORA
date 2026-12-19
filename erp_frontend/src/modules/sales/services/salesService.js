import { salesApi } from "@/shared/services/axios";
import { downloadBlob, todayStr } from "@/shared/utils/downloadBlob";
import { unwrapList, unwrapPaginated } from "@/shared/utils/unwrapList";

export async function fetchProducts(params = {}) {
  const { paginated = false, skip = 0, limit = 1000, ...rest } = params;
  const { data } = await salesApi.get("/products", { params: { skip, limit, ...rest } });
  return paginated ? unwrapPaginated(data) : unwrapList(data);
}

/** GET /products/{id} */
export async function fetchProductById(id) {
  const { data } = await salesApi.get(`/products/${id}`);
  return data;
}

export async function fetchSales(params = {}) {
  const { paginated = false, skip = 0, limit = 1000, ...rest } = params;
  const { data } = await salesApi.get("/sales", { params: { skip, limit, ...rest } });
  return paginated ? unwrapPaginated(data) : unwrapList(data);
}

export async function fetchSalesInfo() {
  const { data } = await salesApi.get("/sales/info");
  return data;
}

export async function createProduct(payload) {
  const { data } = await salesApi.post("/products", payload);
  return data;
}

export async function updateProduct(id, payload) {
  const { data } = await salesApi.put(`/products/${id}`, payload);
  return data;
}

export async function deleteProduct(id) {
  await salesApi.delete(`/products/${id}`);
}

export async function createSale(payload) {
  const { data } = await salesApi.post("/sales", payload);
  return data;
}

export async function updateSale(id, payload) {
  const { data } = await salesApi.put(`/sales/${id}`, payload);
  return data;
}

/** POST /sales/{id}/void — void a recorded sale. */
export async function voidSale(operationId) {
  const { data } = await salesApi.post(`/sales/${operationId}/void`);
  return data;
}

/** DELETE /sales/{id} — voided sales only. */
export async function deleteSale(id) {
  await salesApi.delete(`/sales/${id}`);
}

export async function exportSalesExcel() {
  await downloadBlob(salesApi, "/export/sales", `sales-${todayStr()}.xlsx`);
}

export async function exportProductsExcel() {
  await downloadBlob(salesApi, "/export/products", `products-${todayStr()}.xlsx`);
}

export async function downloadSaleInvoicePdf(operationId) {
  await downloadBlob(salesApi, `/pdf/sales/${operationId}`, `INV-${operationId.slice(0, 8).toUpperCase()}.pdf`);
}
