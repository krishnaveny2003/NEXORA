/** Extract a user-facing message from an axios error. */
export function getApiErrorMessage(err, fallback = "Request failed") {
  const status = err?.response?.status;
  if (status === 500 || status === 502 || status === 503 || status === 504) {
    return "Service unavailable — please try again later.";
  }
  const detail = err?.response?.data?.detail;
  if (Array.isArray(detail)) {
    return detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
  }
  if (typeof detail === "string") {
    return detail;
  }
  if (err?.code === "ERR_NETWORK" || err?.message?.includes("Network Error")) {
    return "Cannot reach server — check your connection.";
  }
  return err?.message || fallback;
}
