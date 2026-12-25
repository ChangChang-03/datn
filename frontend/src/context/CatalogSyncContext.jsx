import { createContext, useContext, useEffect, useState } from 'react';
import { useAuth } from '../hooks/useAuth';
import { courseService } from '../services/courseService';
import { CATALOG_CHANGED } from '../services/catalogChanges';

const CatalogSync = createContext(null);
const REFRESH_MS = 5000;

export function CatalogSyncProvider({ children }) {
  const { token } = useAuth();
  const [snapshot, setSnapshot] = useState(null);

  useEffect(() => {
    let active = true;
    let running = false;
    let queued = false;
    let timeout;
    let previous;
    const controller = new AbortController();

    async function refresh() {
      clearTimeout(timeout);
      if (!active || document.hidden) return;
      if (running) {
        queued = true;
        return;
      }
      running = true;
      try {
        const response = await courseService.getRevisions(controller.signal);
        const data = response?.ok ? response.data?.data : null;
        if (active && data) {
          const serialized = JSON.stringify(data);
          if (serialized !== previous) {
            previous = serialized;
            setSnapshot({ token, data });
          }
        }
      } catch {
        // A transient failure leaves the last successful revision usable until the next check.
      } finally {
        running = false;
        if (active) {
          const delay = queued ? 0 : REFRESH_MS;
          queued = false;
          timeout = setTimeout(refresh, delay);
        }
      }
    }

    refresh();
    document.addEventListener('visibilitychange', refresh);
    window.addEventListener('online', refresh);
    window.addEventListener(CATALOG_CHANGED, refresh);
    return () => {
      active = false;
      controller.abort();
      clearTimeout(timeout);
      document.removeEventListener('visibilitychange', refresh);
      window.removeEventListener('online', refresh);
      window.removeEventListener(CATALOG_CHANGED, refresh);
    };
  }, [token]);

  const value = snapshot?.token === token ? snapshot?.data : null;
  return <CatalogSync.Provider value={value}>{children}</CatalogSync.Provider>;
}

export function useCatalogRevision(courseId) {
  const snapshot = useContext(CatalogSync);
  return courseId === undefined ? snapshot?.catalog : snapshot?.courses?.[courseId];
}
