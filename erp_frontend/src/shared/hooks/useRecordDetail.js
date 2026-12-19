import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getApiErrorMessage } from "@/shared/utils/apiError";

/**
 * Load a single record by route `:id` using the provided fetcher.
 * @param {(id: string) => Promise<object>} fetchById
 */
export function useRecordDetail(fetchById) {
  const { id } = useParams();
  const [record, setRecord] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      if (!id || !fetchById) {
        setLoading(false);
        setError("Missing record id");
        return;
      }
      setLoading(true);
      setError(null);
      try {
        const data = await fetchById(id);
        if (!cancelled) setRecord(data);
      } catch (err) {
        if (!cancelled) {
          setRecord(null);
          setError(getApiErrorMessage(err, "Could not load record"));
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [id, fetchById]);

  return { id, record, loading, error };
}
