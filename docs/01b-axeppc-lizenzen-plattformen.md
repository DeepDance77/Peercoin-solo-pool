# Phase 1 (Teil B) – AxePPC, Lizenzen, Plattformformate

Quellen: `5tratStore-main-main.zip`, `AxeSuite-main.zip`, `5tratum-main.zip`, `umbrel-community-app-store-master.zip`.
Gelesen wurden **Konfiguration, Metadaten und Dokumentation**. Der **Quellcode des AxePPC-Pools lag nicht vor**.
Daher sind Aussagen zu dessen Verhalten Hypothesen. Es wurde nichts ausgeführt.

---

## A. AxePPC – was tatsächlich verifiziert ist

Quelle: `willitmod-dev-ppc/` (Version 0.2.38) im WillItMod Community Store.

| Komponente | Befund |
|---|---|
| Node | Offizielle Peercoin-Release-Binaries **0.15.1ppc** (Docker, amd64/arm64), `prune=2000`, `txindex=0`, `upnp=1` |
| Pool | **Nicht ckpool.** Aktiv ist Backend `cps` (cryptocurrency-pool-server), Image `axeppc-pool:0.2.30`. ckpool-Dateien sind Altlasten (`ckpool.args`, `ckpool.conf`) |
| Coin-Konfiguration | `algorithm: sha256`, `reward: POW`, `version_mask: 1fffe000`. Keine weiteren Peercoin-spezifischen Felder |
| Node-Anbindung | RPC (Port 9902) **und** P2P (Port 9901, `p2p.enabled: true`) |
| Blockabfrage | `blockRefreshInterval: 1000` ms, `jobRebroadcastTimeout: 55` s (Polling; ZMQ nur im Node konfiguriert) |
| Share-Difficulty | Start 64, Min 16, Max 16384, Ziel 15 s, Retarget 90 s, Varianz 30 % (Init-Skript klemmt Min ≥ 16, Max ≤ 1.048.576) |
| Auszahlung | `address` aus `PAYOUT_ADDRESS`; `paymentProcessing` aus; Hinweis in der App: „Base58 `P…` empfohlen" |
| Stratum-Port | Host 8765 → Container 3333 |
| RPC-Freigaben | `rpcbind=0.0.0.0`, `rpcallowip` für 10/8, 172.16/12, 192.168/16 (im Compose wird der RPC-Port nicht veröffentlicht) |

**Eigene Qualifizierung von AxePPC** (`PPC-PAYOUT-STATUS-2026-10-21.json`):
`"miningPayoutReceiptClaimed": false`. Die dokumentierten Tests (9 Stufen, 218 Assertions) betreffen Payout-Adressstatus, Migration und Node-Validierung. **Blockfindung oder erhaltene Mining-Auszahlung wird dort ausdrücklich nicht beansprucht.** Die App-Beschreibung behauptet „has successfully found blocks", ein Beleg dafür liegt in den Dateien nicht vor.

Quell-Repos: `https://github.com/WillItMod/AxePPC` wurde geprüft (`AxePPC-main.zip`). Laut dessen README enthält es **ausschließlich öffentliche Rezeptdateien und keinen Anwendungscode**. Das Build-Repo (`AxePPC_Build`, Revision `0264b623c305…`) ist **privat**. **Der Pool-Code ist damit für uns nicht erreichbar.** Das öffentliche Repo steht auf Version `0.2.30-dev`, der Store auf `0.2.38`.

## B. Hypothesen zur ausbleibenden Blockfindung (nicht belegt)

Aus Konfiguration und den Core-Regeln aus `01-bestandsaufnahme.md` abgeleitet. Jeder Punkt braucht den Pool-Code zur Bestätigung.

1. **Coinbase-/Blockformat:** Die Coin-Konfiguration enthält nur `reward: POW`. Ob der Pool Peercoin-Besonderheiten kennt, ist nicht erkennbar: Transaktionsversion 3 ohne `nTime`, 6-Dezimalstellen-Einheiten, abschließendes `0x00` für die leere `vchBlockSig`. Pools mit Bitcoin-Herkunft serialisieren solche Felder oft nicht.
2. **Version-Rolling:** `version_mask 1fffe000` ändert Bits 13–28 der Header-Version. Der Core akzeptiert jede Version ≥ 6. Der Pool muss aber die **gerollte** Version beim Rekonstruieren von Header und Share-Hash verwenden, sonst stimmt der Hash nicht.
3. **P2P-Anbindung:** Der Pool spricht Peercoin über P2P an. Peercoin-Header und -Transaktionen weichen im Netzwerkformat von Bitcoin ab (`nTime` bei Tx-Version < 3, `nFlags`). Fehlerhafte Blockerkennung ist möglich.
4. **`submitblock` −100:** Peercoin meldet einen fehlgeschlagenen `CheckBlock()` als RPC-Fehler −100 statt als String. Pools, die nur String-Ergebnisse auswerten, könnten abgelehnte Blöcke übersehen.
5. **Bech32-Auszahlung:** Der Hinweis „Base58 empfohlen" deutet an, dass andere Adressformate nicht zuverlässig unterstützt werden.
6. **Beschnittener Node:** `prune=2000` erlaubt keine `getblock`-Abfrage alter Blöcke. Block-Nachweise sollten über `getblockheader` laufen.
7. **Share- statt Netzwerk-Difficulty:** Share-Difficulty 16–16384 hat mit dem Netzwerk-Target nichts zu tun. Entscheidend ist, dass **jeder** Share zusätzlich gegen das echte Target aus `nBits` geprüft wird.

8. **Falsche Difficulty-Quelle:** `getmininginfo.difficulty` zeigt die Difficulty des letzten Blocks, bei einem PoS-Tip also die PoS-Difficulty (siehe `01-bestandsaufnahme.md`, Abschnitt 11). Wer daraus das Blockziel ableitet, prüft gegen den falschen Wert.

Nichts davon ist eine Diagnose. Es sind Prüfpunkte für unsere eigenen Tests (Phase 14).

---

## C. Lizenzen

| Projekt | Lizenz | Folge für uns |
|---|---|---|
| Peercoin Core | MIT | Nutzung und Weitergabe offizieller Binaries möglich, Hinweis behalten |
| ckpool | GPLv3 (laut `LICENSES.md` von AxePPC) | **Kein Code übernehmen** (würde GPL für unser Projekt auslösen) |
| 5tratumOS, AxeSuite, 5tratStore | **BSL 1.1** + `NO_FORK_POLICY` + `COMMERCIAL_LICENSE` | **Kein Code und keine Texte übernehmen**, nichts bündeln oder weitergeben. Lesen zur Analyse ist erlaubt |
| Umbrel Community App Store Template | im ZIP **keine Lizenzdatei** | Das Format (Dateinamen, Felder) ist öffentlich dokumentiert. Eigene Dateien schreiben, nichts kopieren |

- `TRADEMARK.md` der WillItMod-Repos existiert, wurde **nicht gelesen**. Wir verwenden den eigenen Namen „Peercoin Solo Pool" und keine Axe-/5tratum-Marken.
- Unsere eigenen Quellen: MIT oder Apache-2.0, nur mit eigenen oder kompatibel lizenzierten Abhängigkeiten (Prüfung in Phase 11/12).

## D. Plattformformate

### Umbrel (verifiziert aus dem Template)
- `umbrel-app-store.yml`: `id` (nur a–z und `-`), `name`.
- App-Ordner `<store-id>-<app-name>/` mit `umbrel-app.yml` und `docker-compose.yml`.
- `umbrel-app.yml`-Felder: `manifestVersion: 1`, `id`, `name`, `tagline`, `icon`, `category`, `version`, `port`, `description`, `developer`, `website`, `submitter`, `submission`, `repo`, `support`, `gallery`, `releaseNotes`, `dependencies`, `path`, `defaultUsername`, `defaultPassword`.
- Compose: Dienst `app_proxy` mit `APP_HOST: <app-id>_<service>_1` und `APP_PORT`; Dienste mit `user: "1000:1000"`, `init: true`.
- Beobachtet in AxePPC (Spezifikation **nicht** geprüft): Variablen `${APP_DATA_DIR}`, `${APP_PASSWORD}`, `${NETWORK_IP}`, `widgets`, `backupIgnore`, `umbrel_main_network`.

### 5tratumOS (teilweise)
- Das Repo `5tratum` ist Host-, Update- und Installer-Repo mit Raspberry-Pi-4/5-ARM64-Image (v0.8.10).
- Die Store-Apps liegen im **Umbrel-Format** (`umbrel-app.yml` + `docker-compose.yml`). Einzelne Apps nutzen zusätzlich `5tratstore-app.yml`.
- Im Changelog taucht ein Hinweis auf **eigene Stores** („custom store") auf. Eine öffentliche Spezifikation für Drittanbieter-Apps liegt in den ZIPs **nicht** vor.
- Folge: Wir liefern eine **Umbrel-kompatible App**, die in einem eigenen Store installiert werden kann. Ob und wie 5tratumOS einen fremden Store einbindet, ist in Phase 17 praktisch zu klären.

## E. Offene Punkte (Phase 1)

- **AxePPC-Pool-Quellcode**: privat, nicht erreichbar. Abschnitt B bleibt Hypothese. Die Fehlersuche läuft deshalb über unsere eigenen Tests (Phase 14), nicht über Code-Analyse von AxePPC.
- `TRADEMARK.md` lesen (liegt jetzt vor, noch nicht gelesen); 5tratstore-app.yml-Beispiel und Custom-Store-Mechanismus (Phase 17).
- Die offenen Core-Punkte aus `01-bestandsaufnahme.md` (Abschnitt 10).
- Alle Tests (Phase 14).
