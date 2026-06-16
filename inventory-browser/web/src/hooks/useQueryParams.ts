// URL search-params <-> state. The filter/search/pagination state lives in the
// URL (?make=Honda&category=Brakes&sort=napa&page=2), so the view is shareable,
// bookmarkable, and the browser back/forward buttons work. One source of truth.
import { useCallback, useSyncExternalStore } from "react";

function subscribe(cb: () => void) {
  window.addEventListener("popstate", cb);
  window.addEventListener("ib:urlchange", cb);
  return () => {
    window.removeEventListener("popstate", cb);
    window.removeEventListener("ib:urlchange", cb);
  };
}
const getSnapshot = () => window.location.search;

export type Params = Record<string, string>;

export function useQueryParams() {
  const search = useSyncExternalStore(subscribe, getSnapshot);
  const params = Object.fromEntries(new URLSearchParams(search)) as Params;

  const set = useCallback((patch: Params, opts?: { replace?: boolean; resetPage?: boolean }) => {
    const sp = new URLSearchParams(window.location.search);
    for (const [k, v] of Object.entries(patch)) {
      if (v === "" || v == null) sp.delete(k);
      else sp.set(k, v);
    }
    if (opts?.resetPage) sp.delete("page");
    const qs = sp.toString();
    const url = qs ? `?${qs}` : window.location.pathname;
    if (opts?.replace) window.history.replaceState(null, "", url);
    else window.history.pushState(null, "", url);
    window.dispatchEvent(new Event("ib:urlchange"));
  }, []);

  return { params, set };
}
