import { useState, useEffect, useCallback, useRef } from "react";

/**
 * usePolling — calls `fetchFn` immediately and then every `intervalMs`.
 *
 * @param {() => Promise<any>} fetchFn   async function that returns data
 * @param {number}             intervalMs refresh interval in milliseconds
 * @param {any[]}              deps       re-subscribe when these change
 * @returns {{ data, loading, error, refresh }}
 */
export function usePolling(fetchFn, intervalMs = 5000, deps = []) {
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState(null);
  const timerRef = useRef(null);

  const run = useCallback(async () => {
    try {
      const result = await fetchFn();
      setData(result);
      setError(null);
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || "fetch error");
    } finally {
      setLoading(false);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    setLoading(true);
    run();
    timerRef.current = setInterval(run, intervalMs);
    return () => clearInterval(timerRef.current);
  }, [run, intervalMs]);

  return { data, loading, error, refresh: run };
}
