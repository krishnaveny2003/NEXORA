import { useCallback, useEffect, useMemo, useState } from "react";
import { fetchRawMaterials } from "@/modules/purchase/services/purchaseService";
import { shortId } from "@/shared/utils/format";

const PAGE_LIMIT = 1000;

/** Load all raw materials (paginated) and expose id → name lookup helpers. */
export function useRawMaterialLookup() {
  const [map, setMap] = useState(() => new Map());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;

    (async () => {
      setLoading(true);
      setError(null);
      try {
        const next = new Map();
        let skip = 0;
        let total = Infinity;

        while (skip < total) {
          const page = await fetchRawMaterials({ skip, limit: PAGE_LIMIT, paginated: true });
          const items = page.items || [];
          total = page.total ?? items.length;
          for (const m of items) {
            const name = m.raw_material_name || m.raw_material_label || null;
            next.set(m.raw_material_id, name);
          }
          if (!items.length) break;
          skip += items.length;
          if (items.length < PAGE_LIMIT) break;
        }

        if (!cancelled) setMap(next);
      } catch (err) {
        if (!cancelled) setError(err?.message || "Failed to load raw materials");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, []);

  const getName = useCallback(
    (id) => {
      if (!id) return "—";
      return map.get(id) || shortId(id);
    },
    [map]
  );

  return useMemo(() => ({ getName, map, loading, error }), [getName, map, loading, error]);
}
