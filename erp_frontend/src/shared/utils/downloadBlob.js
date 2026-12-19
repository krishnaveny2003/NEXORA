/**
 * Download a file from an authenticated API endpoint.
 *
 * @param {import("axios").AxiosInstance} axiosInstance - pre-configured axios client with auth interceptor
 * @param {string} url - relative or absolute URL to fetch
 * @param {string} filename - name given to the downloaded file (e.g. "purchases-2026-05-23.xlsx")
 * @param {object} [params] - optional query params
 */
export async function downloadBlob(axiosInstance, url, filename, params) {
  const response = await axiosInstance.get(url, {
    responseType: "arraybuffer",
    params,
  });

  const contentType =
    response.headers["content-type"] || "application/octet-stream";

  // Convert arraybuffer → base64 data URL so Chrome always downloads
  // rather than navigating to the blob URL in a new tab.
  const bytes = new Uint8Array(response.data);
  let binary = "";
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  const base64 = window.btoa(binary);
  const dataUrl = `data:${contentType};base64,${base64}`;

  const anchor = document.createElement("a");
  anchor.setAttribute("href", dataUrl);
  anchor.setAttribute("download", filename);
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
}

/** Returns today's date as YYYY-MM-DD for use in filenames. */
export function todayStr() {
  return new Date().toISOString().slice(0, 10);
}
