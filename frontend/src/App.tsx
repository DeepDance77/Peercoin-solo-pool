import { useEffect, useState } from "react";
import { AppProvider, useApp } from "./store.tsx";
import { Login } from "./views/Login.tsx";
import { Overview } from "./views/Overview.tsx";
import { Miners } from "./views/Miners.tsx";
import { Blocks } from "./views/Blocks.tsx";
import { Diagnostics } from "./views/Diagnostics.tsx";
import { Connection } from "./views/Connection.tsx";
import { Settings } from "./views/Settings.tsx";

const ROUTES = [
  { id: "uebersicht", label: "Übersicht", view: Overview }, { id: "miner", label: "Miner", view: Miners }, { id: "bloecke", label: "Blöcke", view: Blocks },
  { id: "diagnose", label: "Diagnose", view: Diagnostics }, { id: "verbindung", label: "Verbindung", view: Connection }, { id: "einstellungen", label: "Einstellungen", view: Settings },
] as const;

function currentRoute(): string {
  const h = typeof window === "undefined" ? "" : window.location.hash.replace(/^#\/?/, "");
  return ROUTES.some((r) => r.id === h) ? h : "uebersicht";
}

function Shell() {
  const { live, logout } = useApp();
  const [route, setRoute] = useState(currentRoute());
  useEffect(() => {
    const on = () => setRoute(currentRoute());
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  const View = (ROUTES.find((r) => r.id === route) ?? ROUTES[0]).view;
  const liveText = live === "open" ? "Live" : live === "connecting" ? "Verbinde …" : "Aktualisierung per Abfrage";
  return (
    <>
      <header className="app-header">
        <div className="inner">
          <div className="brand"><img src="/favicon.svg" alt="" width={24} height={24} />Peercoin Solo Pool</div>
          <nav className="tabs" aria-label="Bereiche">
            {ROUTES.map((r) => <a key={r.id} href={`#/${r.id}`} aria-current={r.id === route ? "page" : undefined}>{r.label}</a>)}
          </nav>
          <span className="live" title="Verbindung für Live-Daten"><span className={`dot ${live === "open" ? "ok" : live === "connecting" ? "warn" : ""}`} />{liveText}</span>
          <button className="btn secondary" onClick={() => void logout()}>Abmelden</button>
        </div>
      </header>
      <main><View /></main>
    </>
  );
}

function Gate() {
  const { loggedIn } = useApp();
  return loggedIn ? <Shell /> : <Login />;
}

export function App({ baseUrl = "" }: { baseUrl?: string }) {
  return <AppProvider baseUrl={baseUrl}><Gate /></AppProvider>;
}
