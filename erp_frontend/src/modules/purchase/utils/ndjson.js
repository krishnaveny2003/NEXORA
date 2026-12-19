/** Parse newline-delimited JSON from purchase streaming endpoints. */
export function parseNdjson(text) {
  if (!text || !String(text).trim()) {
    return [];
  }
  return String(text)
    .trim()
    .split("\n")
    .filter(Boolean)
    .map((line) => JSON.parse(line));
}
