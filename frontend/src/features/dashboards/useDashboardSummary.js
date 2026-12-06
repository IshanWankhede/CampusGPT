import { useCallback, useEffect, useState } from "react";
import { apiFetch } from "../../services/api";

export function useDashboardSummary(enabled = true) {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(enabled);
  const [error, setError] = useState(null);
  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    if (!enabled) return undefined;
    let active = true;
    apiFetch("/structure/dashboard-summary")
      .then((data) => {
        if (active) {
          setSummary(data);
          setError(null);
        }
      })
      .catch((err) => {
        if (active) setError(err.message || "Unable to load dashboard summary");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [enabled, reloadTick]);

  const refresh = useCallback(() => {
    if (!enabled) return;
    setLoading(true);
    setReloadTick((t) => t + 1);
  }, [enabled]);

  return { summary, loading, error, refresh };
}
