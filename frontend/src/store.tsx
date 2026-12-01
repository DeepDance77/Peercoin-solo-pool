// Anwendungszustand: Anmeldung, Uebersichtsdaten (Live per WebSocket, Ersatz per Abfrage) und der API-Client.
import { createContext, createElement, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { ApiClient, ApiRequestError } from "./lib/api.ts";
import { LiveConnection, wsUrlFor, type LiveState } from "./lib/live.ts";
import type { AuthState, Overview } from "./lib/types.ts";

const TOKEN_KEY = "pspToken";
function readToken(): string | null { try { return sessionStorage.getItem(TOKEN_KEY); } catch { return null; } }
function writeToken(t: string | null): void {
  try { if (t) sessionStorage.setItem(TOKEN_KEY, t); else sessionStorage.removeItem(TOKEN_KEY); } catch { /* Speicher gesperrt: Anmeldung gilt nur bis zum Neuladen */ }
}

export interface AppState {
  api: ApiClient;
  auth: AuthState | null;
  authError: string | null;
  loggedIn: boolean;
  overview: Overview | null;
  overviewError: string | null;
  live: LiveState;
  /** Zaehler, der bei jedem Block- oder Ereignis-Push steigt; Ansichten laden dann ihre Listen neu. */
  pushTick: number;
  login(password: string): Promise<void>;
  setup(password: string, code: string): Promise<void>;
  logout(): Promise<void>;
  refreshOverview(): Promise<void>;
}

const Ctx = createContext<AppState | null>(null);
export function useApp(): AppState {
  const v = useContext(Ctx);
  if (!v) throw new Error("AppProvider fehlt");
  return v;
}

export function AppProvider({ children, baseUrl = "" }: { children: ReactNode; baseUrl?: string }) {
  const tokenRef = useRef<string | null>(readToken());
  const [loggedIn, setLoggedIn] = useState(tokenRef.current !== null);
  const [auth, setAuth] = useState<AuthState | null>(null);
  const [authError, setAuthError] = useState<string | null>(null);
  const [overview, setOverview] = useState<Overview | null>(null);
  const [overviewError, setOverviewError] = useState<string | null>(null);
  const [live, setLive] = useState<LiveState>("closed");
  const [pushTick, setPushTick] = useState(0);

  const dropSession = useCallback(() => {
    tokenRef.current = null; writeToken(null); setLoggedIn(false); setOverview(null);
  }, []);
  const api = useMemo(() => new ApiClient({ baseUrl, getToken: () => tokenRef.current, onUnauthorized: dropSession }), [baseUrl, dropSession]);

  const loadAuth = useCallback(async () => {
    try { setAuth(await api.authState()); setAuthError(null); }
    catch (e) { setAuthError(e instanceof ApiRequestError ? e.message : "Keine Verbindung zum Pool"); }
  }, [api]);
  useEffect(() => { void loadAuth(); }, [loadAuth]);

  const refreshOverview = useCallback(async () => {
    if (!tokenRef.current) return;
    try { setOverview(await api.overview()); setOverviewError(null); }
    catch (e) { setOverviewError(e instanceof ApiRequestError ? e.message : "Fehler beim Laden"); }
  }, [api]);

  // Live-Daten; solange die Verbindung nicht offen ist, wird zusaetzlich alle 10 Sekunden abgefragt.
  useEffect(() => {
    if (!loggedIn) return;
    void refreshOverview();
    const conn = new LiveConnection({
      url: wsUrlFor(window.location), getToken: () => tokenRef.current, onState: setLive, onUnauthorized: dropSession,
      onMessage: (topic, data) => {
        if (topic === "overview") { setOverview(data as Overview); setOverviewError(null); }
        else if (topic === "block" || topic === "event") setPushTick((n) => n + 1);
      },
    });
    conn.start();
    return () => conn.stop();
  }, [loggedIn, refreshOverview, dropSession]);
  useEffect(() => {
    if (!loggedIn || live === "open") return;
    const t = setInterval(() => { void refreshOverview(); }, 10000);
    return () => clearInterval(t);
  }, [loggedIn, live, refreshOverview]);

  const login = useCallback(async (password: string) => {
    const r = await api.login(password);
    tokenRef.current = r.token; writeToken(r.token); setLoggedIn(true);
  }, [api]);
  const setup = useCallback(async (password: string, code: string) => {
    await api.setup(password, code);
    await loadAuth();
    await login(password);
  }, [api, loadAuth, login]);
  const logout = useCallback(async () => {
    try { await api.logout(); } catch { /* Sitzung wird lokal in jedem Fall beendet */ }
    dropSession();
  }, [api, dropSession]);

  const value: AppState = { api, auth, authError, loggedIn, overview, overviewError, live, pushTick, login, setup, logout, refreshOverview };
  return createElement(Ctx.Provider, { value }, children);
}

/** Laedt Daten einmal und danach bei jedem Push oder alle `everyMs`. Fehler bleiben als Text, die letzten Daten bleiben sichtbar. */
export function useLoad<T>(load: () => Promise<T>, deps: readonly unknown[], everyMs = 15000): { data: T | null; error: string | null; reload(): void } {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [n, setN] = useState(0);
  const { pushTick } = useApp();
  const loadRef = useRef(load);
  loadRef.current = load;
  useEffect(() => {
    let alive = true;
    const run = async () => {
      try { const r = await loadRef.current(); if (alive) { setData(r); setError(null); } }
      catch (e) { if (alive) setError(e instanceof ApiRequestError ? e.message : "Fehler beim Laden"); }
    };
    void run();
    const t = everyMs > 0 ? setInterval(() => { void run(); }, everyMs) : null;
    return () => { alive = false; if (t) clearInterval(t); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [n, pushTick, everyMs, ...deps]);
  return { data, error, reload: () => setN((x) => x + 1) };
}
