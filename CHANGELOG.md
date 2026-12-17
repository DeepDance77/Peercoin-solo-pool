# Changelog

Format: Keep a Changelog, Versionierung nach SemVer.

## 0.2.11
- Die Einstellungen zeigen ganz oben die **laufende Version** (auch in `/api/settings` und `/api/health` als `version`), damit man nach einem Update sieht, ob die neue Version wirklich läuft.
- **Fehler behoben: Die Einstellungen „Datenbank-Cache“, „Maximale Verbindungen“ und „Speicher begrenzen“ wurden nur gespeichert und nie an die Node weitergegeben.** Jetzt schreibt der Pool sie in `node-tuning.env`, die die Node beim Start liest (nur Werte, die vom Standard abweichen). Sie wirken nach einem Neustart der App; liest die Node die Datei vor dem Pool, braucht es einen zweiten Neustart. Nicht mit einer echten Node getestet.
- „Speicher begrenzen“ heißt jetzt **„Prune-Modus (Speicher begrenzen)“**, mit klarerem Hilfetext.

## 0.2.10
- Das Logo oben rechts im Dashboard ist jetzt dasselbe Icon wie im App Store und als Tab-Symbol (Münze mit Spitzhacken, eigene Farbe je Coin). Keine Funktionsänderung.

## 0.2.9
- Neues Icon je Coin (Farbverlauf, eigene Farbe); Tab-Symbol des Dashboards ist jetzt dasselbe wie das Icon im App Store. Keine Funktionsänderung.

## 0.2.8 (2026-12-05)
- Jede Node weist jetzt ausdrücklich aus, dass sie eine **SHA-256-basierte Node** ist (doppeltes SHA-256, „SHA256d“): Badge „SHA-256-Node“ im Kopf und Hinweis im Reiter Projekt (DE/EN).

## 0.2.7 (2026-12-05)
- Dashboard **zweisprachig (Deutsch/Englisch)**: Umschalter „DE | EN“ oben, die Wahl wird im Browser gemerkt; ohne Wahl richtet sich die Sprache nach dem Browser (deutsch → Deutsch, sonst Englisch). Zahlen- und Datumsformat folgen der Sprache. Hinweis: Meldungen, die das Backend selbst liefert (z. B. Fehlertexte der Server-Prüfung), erscheinen nur dann auf Englisch, wenn sie im Wörterbuch `frontend/src/lib/en.ts` stehen; sonst bleiben sie deutsch. Ein Test stellt sicher, dass jeder Dashboard-Text eine englische Übersetzung hat.
- Die Spendenadressen stehen in farbig umrandeten Feldern (je Coin eine eigene Farbe).

## 0.2.6 (2026-12-05)
- Neuer Reiter **Projekt** (warum es das Projekt gibt, keine Pool-Gebühr, Betrieb auf dem eigenen Raspberry Pi, kostenlose Updates, Kontakt) und eine Zeile mit freiwilligen Spendenadressen (BCH, DGB, BTC) am Fuß jeder Seite.
- Kachel „Beste Difficulty seit letztem Block": Beim ersten Start nach dem Update wird der Wert aus den gespeicherten Shares seit dem letzten gefundenen Block nachgerechnet, statt bei 0 zu beginnen. Berechnung identisch zur Spalte „Bester Share" auf der Seite Miner. Hinweis: Ein Miner wie der Bitaxe zeigt seinen Bestwert seit *seinem* Start und zählt auch Hashes, die nie als Share gesendet wurden; der Pool kennt nur gesendete, gültige Shares.

## 0.2.5 (2026-12-05)
- Peercoin Core 0.15.2 → **0.15.3ppc** (laut Release-Notes: neue Checkpoints und Sicherheitskorrekturen). Neue Download-Adressen und SHA256-Werte in `peercoin-node/versions.env`; `peercoind --version` der amd64-Datei meldet v0.15.3.0. **Nicht getestet:** Start auf dem Pi 5 mit dem neuen Binary; der Pool-Code wurde gegen den Quelltext 0.15.2 geschrieben.

## 0.2.4 (2026-12-05)
- Dashboard (Übersicht/Node): Die Kachel „Blockhöhe“ ist ersetzt durch **„Beste Difficulty seit letztem Block“**: die höchste Difficulty, die ein Miner mit einem gültigen Share erreicht hat, mit Worker und Startzeit der Zählung. Sobald der Pool einen Block findet, beginnt die Zählung von vorn; der Bestwert der abgeschlossenen Runde steht als Hinweis daneben. Der Wert wird in der Datenbank gespeichert (neue Tabelle `pool_round`, Schema-Version 2) und übersteht Neustarts. Die Blockhöhe steht weiter beim Synchronisierungsstand und bei gefundenen Blöcken.

## 0.2.3 (2026-12-05)
- Dashboard: Unter *Einstellungen → Auszahlung* und auf der Seite *Verbindung* steht jetzt, in welcher Form die Adresse einzugeben ist (`P…` oder `pc1…`, im Miner `<Adresse>.<Workername>`). Die Texte stehen je Coin in `frontend/src/lib/coin.ts`.

## 0.2.2 (2026-12-03)
- **Zweiter Blockfund-Fehler behoben, gefunden mit der Mainnet-Prüfung:** Die Mainnet-Node meldet `rules: ["csv", "!segwit"]`. Das Ausrufezeichen bedeutet „aktiv und verpflichtend“. Der Pool erkannte nur `segwit` ohne Ausrufezeichen und baute deshalb Blöcke ohne Witness-Commitment. Das ging nur gut, solange keine Transaktion mit Witness-Daten in der Vorlage lag, und hätte sonst einen ungültigen Block ergeben. Jetzt zählt `!segwit` wie `segwit`.
- Neues Skript `scripts/mainnet_proposal_check.py`: lässt die echte Mainnet-Node einen vom Pool gebauten Block über `getblocktemplate(mode=proposal)` bewerten (ohne Proof-of-Work, es wird nichts eingereicht), mit zwei Gegenproben. Am 2026-12-03 auf dem Pi: gültig mit und ohne Witness-Commitment, beide Gegenproben abgelehnt.
- Dashboard: Kommt der Live-Kanal nicht zustande (im App-Fenster von 5tratumOS; im normalen Browser ist es „Live“), steht nach 4 s „Aktualisierung alle 10 s“ statt dauerhaft „Verbinde …“.

## 0.2.1 (2026-12-03)
- **Blockfund-Fehler behoben, gefunden im Regtest gegen einen echten Peercoin Core 0.15.2:** Die Node meldet `rules: ["csv"]` (SegWit nicht aktiv), liefert aber trotzdem ein `default_witness_commitment`. Der Pool schrieb daraufhin Witness-Daten in die Coinbase, und die Node lehnte den Block mit `unexpected-witness` ab. Jetzt wird das Commitment nur noch verwendet, wenn `segwit` in `rules` steht.
- Live-Test bestanden: danach nahm die echte Node alle 3 Testblöcke an (Raspberry Pi 5, Regtest).
- Neue Tests: `test_commitment_is_ignored_unless_segwit_is_active`, `test_commitment_without_active_segwit_gives_block_without_witness`.

## 0.2.0 (2026-12-03)
- **Kein Passwort und keine Ersteinrichtung mehr.** Das Dashboard öffnet direkt. Entfernt: Login, Abmelden, Passwort ändern, Einrichtungscode, `/api/auth/*`, Token im Browser.
- Neuer Schutz ohne Passwort: Host-Allow-List gegen DNS-Rebinding (`ALLOWED_HOSTS` für eigene Namen), Herkunftsprüfung für alle Änderungen und für den WebSocket. Auszahladresse ändern verlangt weiter eine Bestätigung. Hinweis „kein Passwort“ in Fußzeile und unter Einstellungen.
- Neues Design: **DeepDance PPC Solo Node** mit neuem Logo oben rechts auf jeder Seite, farbige Bereiche je Seite, aufgeräumtere Karten und Tabellen, Bereichsbuchstaben aus den Titeln entfernt.
- Healthcheck des Pool-Containers ruft jetzt `/api/health/live` auf.
- Ein Update behält alle Daten; die Datei `secrets/setup-code` aus 0.1.x wird beim Start gelöscht.

## [Unreleased]

## [0.1.4]
- Fix: Die Node meldete dauernd "http work queue depth exceeded" und lehnte RPC-Anfragen ab. Ursache (aus dem Log des Pi abgelesen): Long-Poll-Anfragen des Pools belegten RPC-Threads der Node bis zum naechsten Block; nach wenigen Wiederholungen waren alle Threads blockiert. Long-Poll ist jetzt standardmaessig aus; neue Bloecke erkennt der Watchdog (getbestblockhash jede Sekunde), Vorlagen werden alle 30 s ohne Blockieren aufgefrischt. Zusaetzlich -rpcthreads=8 und -rpcworkqueue=64 fuer die Node.

## [0.1.3]
- Fix: Das Dashboard lieferte Fehler 500 fuer jede Seite: Der Content-Security-Policy-Header endete auf ein Leerzeichen, das uvicorn/h11 ablehnt ("Illegal header value"). Auf dem Raspberry Pi gemessen und mit echtem uvicorn nachgestellt.

## [0.1.2]
- Fix: Dashboard-API antwortete auf jeden Aufruf mit HTTP 422 (verzoegerte Annotationen in `backend/app/main.py` machten FastAPI `request` zum Query-Parameter). Auf dem Raspberry Pi gemessen.
- Umbrel-/5tratumOS-App: Dashboard-Port 8780 wird direkt veroeffentlicht (5tratumOS startet keinen app_proxy).

## [0.1.1]
- Fix: Node-Container stuerzte auf dem Raspberry Pi 5 sofort nach dem Start ab (Exit-Code 139, Segmentation Fault im Staking-Thread). Der Entrypoint startet peercoind jetzt mit `-nominting`. Auf echter Hardware gemessen.

## [0.1.0]
- Erste veroeffentlichte Version (Images gebaut; auf dem Pi stuerzte die Node ab, siehe 0.1.1).

## Entwicklung bis 0.1.0
- Phase 1: Bestandsaufnahme Peercoin Core 0.15.2 und AxePPC (nur Dokumentation)
- Phase 2: Architektur und Projektgerüst (noch keine Funktion)
- Phase 3: Node-Container (Dockerfile, Entrypoint mit rpcauth, Healthcheck), RPC-Client, Node-Statusmodul, Einheiten; nur per Simulation getestet
- Phase 4: Target-Modul (SetCompact-Port, Core-Testvektoren), Vorlagen-Parser mit Konsistenzprüfungen, Vorlagen-Manager (Long-Poll, Watchdog); nur per Simulation getestet
- Phase 5: Stratum-V1-Server (Protokoll, Sessions, Version-Rolling, Job-Registry mit Stale-Logik, Dispatcher, Verbindungslimits); Share-Handler lehnt bis Phase 7 alles ab; nur per Simulation getestet
- Phase 6: Adressdecoder (Base58Check, Bech32, Netzprüfung, Gegenprüfung mit `validateaddress`), Coinbase nach Core-Regeln (Version 3, BIP34, Witness-Commitment), Merkle-Zweig, Job-Factory; nur per Simulation getestet
- Phase 7: Header und SHA256d (gegen Genesis-Blöcke des Cores geprüft), Share-Validierung mit unabhängiger Netzwerk-Target-Prüfung, Diagnosedatensätze, Duplikat- und Stale-Behandlung, Version-Rolling; End-to-End-Test über TCP
- Phase 8: Blockbau mit unabhängiger Gegenprüfung, Einreicher (Journal, Wiederholung, Auswertung inkl. Fehler −100 mit `proposal`-Diagnose), Statusverfolgung bis zur Reife (Wallet-Zählweise), Wiederherstellung nach Neustart; nur gegen simulierten Core getestet
- Phase 9: VarDiff je Miner (fest/automatisch, Minimum, Maximum, unbegrenzt, Zielzeit, Intervall, Schrittbegrenzung), statistisch abgesicherter Regler (Poisson-Entscheidungen, feste Messzeitpunkte, Hysterese, Wiedererkennung), Server-Anbindung nur für den betroffenen Miner; per Simulation vermessen
- Phase 10: Miner-Verwaltung (automatische Erkennung, Zähler, Verbindungsstatistik, Hashrate-Fenster 1 min bis 24 h mit Schutz vor Einzel-Share-Ausreißern, Verbindungsversuche, Speichergrenzen, Export/Import); Integration über den echten Server getestet
- Phase 11: Backend (SQLite mit Migrationen, validierte Einstellungen, Admin-Login mit scrypt und Einrichtungscode, Ereignis-Speicherung ohne den Mining-Pfad zu bremsen, Backup/Restore, API mit 31 Endpunkten, WebSocket-Verteiler, Laufzeit-Verdrahtung aller Bausteine zu einem Pool-Prozess); Gesamtpool-Test mit echter Datenbank und TCP-Stratum; FastAPI-Transport nicht ausgeführt
- Phase 12: Web-Dashboard (React/TypeScript, esbuild): Übersicht mit Node, Pool, Wallet und Difficulty, Miner, Blockhistorie, Mining-Diagnose mit Share-Rohdaten, Verbindungsdaten mit kopierfertiger Miner-Konfiguration, Einstellungen, Auszahladresse mit Bestätigung, Passwort, Backup/Restore, Konfigurations-Export/-Import; Browser-Test in Chromium gegen den echten Pool; Fehler beim Zählen von Blöcken (Doppelzählung bei gleichzeitiger Statusabfrage) behoben
- Phase 13: Diagnose-Export je Block (Header-Hash-Gegenprobe, auslösender Share, Node-Antwort, optional Blockkörper) als API und Download; `docs/13-diagnostik.md`
- Phase 14: Eigenständiger Stratum-Testminer (11 Szenarien, rechnet mit eigenem Code), Szenario-Tests gegen den echten Pool, Mutationstest, Regtest-Skript gegen echten Core (nur Selbsttest gelaufen), `docs/14-testumgebung.md`
- Phase 15: `docker-compose.yml` (Node + Pool, internes RPC-Netz, Healthchecks, Logbegrenzung, Speicherlimits, Neustart), mehrstufiges Pool-`Dockerfile` (amd64/arm64), `.env.example`; Node akzeptiert mehrere RPC-Netze; `PUBLIC_STRATUM_PORT` für die Verbindungsseite; `websockets` als Abhängigkeit ergänzt; **nicht gebaut/gestartet**
- Phase 16: Anleitung für Raspberry Pi 5 und Prüfbericht-Skript `scripts/pi_check.sh` (nicht auf einem Pi ausgeführt)
- Phase 17: 5tratumOS-Dokumentation (Umbrel-kompatible App, Einbindung fremder Stores ungeklärt)
- Phase 18: Umbrel-App (`umbrel/`: Store-Manifest, App-Manifest, Compose mit Init-Dienst, Icon), `scripts/render_store.py`, 10 Tests; nicht in umbrelOS installiert
- Phase 19: vollständige README, `VERSION` (0.1.0) mit Konsistenzprüfung, GitHub-Workflows (CI, Docker amd64/arm64, Security, Release), Dependabot, Lizenzübersicht; Workflows nicht auf GitHub ausgeführt
