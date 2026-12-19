import { useEffect, useRef, useState } from "react";
import { useDebouncedValue } from "@/shared/hooks/useDebouncedValue";

/**
 * Debounced server search: calls searchFn(query) when user types.
 * When query is empty, results is null (caller shows full list).
 */
export function useDebouncedServerSearch(searchFn, delayMs = 350) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const debouncedQuery = useDebouncedValue(query, delayMs);
  const searchFnRef = useRef(searchFn);
  searchFnRef.current = searchFn;

  useEffect(() => {
    const trimmed = debouncedQuery.trim();
    if (!trimmed) {
      setResults(null);
      setLoading(false);
      setError(null);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);

    searchFnRef
      .current(trimmed)
      .then((data) => {
        if (!cancelled) {
          setResults(data);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [debouncedQuery]);

  function clear() {
    setQuery("");
    setResults(null);
    setError(null);
  }

  return { query, setQuery, results, loading, error, clear, isActive: Boolean(query.trim()) };
}
