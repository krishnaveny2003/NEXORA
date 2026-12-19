/** Normalize list API responses that may be bare arrays or paginated envelopes. */
export function unwrapList(data) {
  return Array.isArray(data) ? data : (data?.items ?? []);
}

/** Normalize a paginated list response into `{ items, total, skip, limit }`. */
export function unwrapPaginated(data) {
  if (Array.isArray(data)) {
    return { items: data, total: data.length, skip: 0, limit: data.length };
  }
  return {
    items: data?.items ?? [],
    total: data?.total ?? 0,
    skip: data?.skip ?? 0,
    limit: data?.limit ?? 0,
  };
}
