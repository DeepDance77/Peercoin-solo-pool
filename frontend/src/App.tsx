import { useEffect, useState } from "react";
import { AppProvider, useApp } from "./store.tsx";
import { Logo } from "./Logo.tsx";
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
  const { live } = useApp();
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
        <div className="inner top">
          <div className="title">
            <span className="app-name">Peercoin Solo Pool</span>
            <span className="live" title="Verbindung für Live-Daten"><span className={`dot ${live === "open" ? "ok" : live === "connecting" ? "warn" : ""}`} />{liveText}</span>
          </div>
          <a className="brand" href="#/uebersicht" aria-label="DeepDance PPC Solo Node">
            <span className="wordmark"><b>DeepDance</b><i>PPC Solo Node</i></span>
            <Logo size={54} />
          </a>
        </div>
        <div className="inner">
          <nav className="tabs" aria-label="Bereiche">
            {ROUTES.map((r) => <a key={r.id} data-tab={r.id} href={`#/${r.id}`} aria-current={r.id === route ? "page" : undefined}>{r.label}</a>)}
          </nav>
        </div>
      </header>
      <main data-page={route}><View /></main>
      <footer className="app-footer">
        DeepDance PPC Solo Node · Dieses Dashboard hat kein Passwort. Nur im eigenen Heimnetz betreiben und nie ins Internet freigeben.
      </footer>
    </>
  );
}

export function App({ baseUrl = "" }: { baseUrl?: string }) {
  return <AppProvider baseUrl={baseUrl}><Shell /></AppProvider>;
}
