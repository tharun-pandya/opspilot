import { useCallback, useEffect, useState } from "react";

export function useAsync(fn) {
  const [state, setState] = useState({ data: null, loading: true, error: null });
  const [nonce, setNonce] = useState(0);
  const reload = useCallback(() => setNonce((value) => value + 1), []);

  useEffect(() => {
    let active = true;
    setState({ data: null, loading: true, error: null });
    fn().then(
      (data) => {
        if (active) {
          setState({ data, loading: false, error: null });
        }
      },
      (error) => {
        if (active) {
          setState({ data: null, loading: false, error });
        }
      },
    );
    return () => {
      active = false;
    };
  }, [fn, nonce]);

  return { ...state, reload };
}
