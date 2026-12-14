import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { getConfig, getHealth } from "../api/client";

export const ConfigContext = createContext(null);

export function ConfigProvider({ children }) {
  const [config, setConfig] = useState(null);
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(null);

  const load = useCallback(() => {
    getConfig().then(
      (value) => {
        setConfig(value);
        setError(null);
      },
      (failure) => setError(failure),
    );
    getHealth().then(setHealth, () => setHealth(null));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <ConfigContext.Provider value={{ config, health, error, reload: load }}>
      {children}
    </ConfigContext.Provider>
  );
}

export function useConfig() {
  return useContext(ConfigContext) || { config: null, health: null, error: null };
}
