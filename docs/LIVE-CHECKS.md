# Live-Prüfungen (nur auf echter Hardware möglich)

Diese Punkte konnte ich in meiner Umgebung (kein Netzwerk, kein Docker, kein Pi) **nicht** ausführen. Sie werden gesammelt und später mit dir abgearbeitet. Bis dahin gilt nichts davon als geprüft.

## Phase 3 – Node
- [ ] `peercoin-node/versions.env.example` nach `versions.env` kopieren und die vier Werte aus dem Release `v0.15.3ppc` eintragen.
- [ ] Image bauen (amd64 und arm64), Build läuft durch, SHA256 stimmt.
- [ ] Container starten: `peercoind` läuft, `docker inspect` zeigt `healthy` (Start kann bis zu 10 Minuten dauern).
- [ ] Node synchronisiert bis zur aktuellen Höhe; Dauer und Datengröße notieren (für die Prune-Entscheidung).
- [ ] Container neu starten: **kein** erneuter Voll-Sync, RPC-Zugang bleibt gleich, RPC erreichbar.
- [ ] RPC-Port 9902 ist von außen **nicht** erreichbar.
- [ ] Tatsächliche Feldnamen von `getblockchaininfo`, `getnetworkinfo`, `getmininginfo`, `getdifficulty`, `getblock` mit der echten Node abgleichen (Ausgabe an mich schicken).

## Phase 4 – Vorlagen
- [ ] Echte `getblocktemplate`-Antwort (Mainnet, synchronisierter Node) als JSON speichern und an mich schicken. Ich prüfe damit Parser, `target`/`bits`-Konsistenz und das Witness-Commitment gegen reale Daten.
- [ ] Ohne `rules:["segwit"]` aufrufen und notieren, welche Fehlermeldung kommt (bestätigt die Annahme aus dem Quellcode).
- [ ] Mainnet ohne Peers (Netzwerk getrennt) und während des Syncs: Fehlercodes −9 und −10 bestätigen.
- [ ] `coinbasevalue` der echten Vorlage notieren und mit der erwarteten Belohnung vergleichen (Einheiten: 1 PPC = 1.000.000).
- [ ] Long-Poll mit echtem Core: Wie schnell kommt nach einem neuen Block die neue Vorlage? (Log des Managers: `watchdog_triggers` darf selten sein.)

## Phase 5 – Stratum
- [ ] Echten Miner (z. B. Bitaxe) auf `stratum+tcp://<IP>:9876` richten. Erwartung bis Phase 7: Verbindung und Authorize klappen, Difficulty und Jobs kommen an, Shares werden **absichtlich abgelehnt**.
- [ ] Prüfen, dass der Miner `set_difficulty` und `notify` annimmt und nicht dauernd neu verbindet (Log des Servers: `disconnected`-Gründe).
- [ ] Version-Rolling: Miner-Log prüfen, ob er `version-rolling.mask = 1fffe000` akzeptiert und im Submit eine sechste Angabe (`version_bits`) sendet.
- [ ] Prevhash-Darstellung mit echtem Miner/Block bestätigen (Shares werden erst ab Phase 7 gültig, hier nur: Miner arbeitet am richtigen Block).
- [ ] Reconnect-Verhalten (Netzwerkkabel ziehen): Miner verbindet sich neu, bekommt neue Extranonce1 und Job.

## Phase 6 – Coinbase und Auszahladresse
- [ ] Eine echte Peercoin-Adresse aus deiner Wallet (Mainnet) an `decode_address` geben und prüfen, dass sie angenommen wird. Bei Base58 (`P...`) und, falls vorhanden, Bech32 (`pc1...`).
- [ ] Dieselbe Adresse mit `validateaddress` an deiner Node prüfen: `scriptPubKey` muss dem lokal berechneten Script entsprechen (`verify_with_node` macht genau das).
- [ ] **Wichtigster Test:** Aus einer echten Vorlage einen Block bauen (Coinbase + Header, Phase 8) und mit `getblocktemplate` im Modus `proposal` prüfen lassen. Erwartung: `null`. Jede Abweichung (z. B. `bad-cb-height`, `bad-cb-amount`, `bad-cb-length`) zeigt sofort einen Fehler in der Coinbase.
- [ ] Prüfen, ob der Core die Coinbase mit `default_witness_commitment` der Vorlage akzeptiert (Witness-Wurzel unverändert, da Witness-Nonce = 32 Nullbytes).

## Phase 7 – Shares
- [ ] **Wichtig:** Echten Miner (z. B. Bitaxe) anschließen. Erwartung: Der Server akzeptiert Shares (Log: `accepted`, Grund `share-ok`). Werden **alle** Shares als `low-difficulty` abgelehnt, stimmt die Byte-Reihenfolge oder das Zahlenformat nicht: dann bitte das Server-Log mit den Share-Datensätzen (Header-Hex, Hash) an mich schicken.
- [ ] Share-Rate prüfen: Mit Start-Difficulty D sollte ein Miner mit Hashrate H etwa alle D·2³²/H Sekunden einen Share senden. Große Abweichung deutet auf falsche Hash-Berechnung hin.
- [ ] Version-Rolling im Miner-Log: Shares mit `version_bits` müssen akzeptiert werden (Status `accepted`, Version ≠ 6 im Datensatz).
- [ ] Nach einem neuen Block (alle paar Minuten): Shares zum alten Job erscheinen als `stale`, nicht als `rejected`.
- [ ] `ntime`-Verhalten: Es dürfen keine Ablehnungen mit Grund `ntime-out-of-range` auftreten. Falls doch, Miner-Modell und Log an mich.
- [ ] Gegenprobe der Hash-Berechnung an einem **echten Peercoin-Block** (Header-Hex aus `getblockheader <hash> false` und `getblock`): `SHA256d(Header)` muss dem Block-Hash entsprechen. Genesis ist bereits im Test, ein aktueller Block wäre die zusätzliche Bestätigung.

## Phase 8 – Blockeinreichung
- [ ] **Wichtigster Test des ganzen Projekts:** Auf **Regtest** einen echten Block über den Pool minen (leichtes Target, `PEERCOIN_NETWORK=regtest`). Erwartung: Status `node_accepted`, Block ist mit `getblock` sichtbar, die Coinbase zahlt an die Auszahladresse.
- [ ] Auf Regtest 61 Blöcke nachlegen: Der Block muss `mature` werden (Wallet-Zählweise `60 + 1`).
- [ ] Bewusst fehlerhaften Block einreichen (z. B. Coinbase-Wert +1) und prüfen, dass Fehler −100 samt Grund aus dem `proposal`-Modus im Datensatz steht (`bad-cb-amount`).
- [ ] Antwort von `submitblock` bei einem schon bekannten Block notieren (`duplicate`).
- [ ] Node während der Einreichung stoppen: Block bleibt im Journal (`blocks.jsonl`), nach Neustart der Node wird er erneut gesendet, solange der Tip gleich ist.
- [ ] Mit einer gerollten Block-Version (Version-Rolling) einen Block finden oder per `proposal` prüfen, ob der Core Versionen wie `0x1fffe006` akzeptiert.
- [ ] Deine Aussage „520 Blöcke": im Wallet nachsehen, bei wie vielen Bestätigungen ein selbst gefundener PoW-Block als reif gilt. Erwartung laut Code: 501 (Mainnet).

## Phase 9 – VarDiff
- [ ] Echten Miner anschließen und beobachten: Nach wenigen Minuten sollte die Difficulty so liegen, dass etwa alle 15 s ein Share kommt (Share-Rate im Log). Bitte die Zeitreihe der `difficulty_changed`-Ereignisse (alt, neu, Grund, Hashrate) an mich schicken.
- [ ] Schnelles Gerät (z. B. S19/S21): Wie lange dauert der Anstieg von 256 auf den Zielwert? Erwartung laut Simulation: unter einer Minute.
- [ ] Langsames Gerät (z. B. Bitaxe, USB-Stick): Wird die Difficulty ohne Hin und Her gefunden? Erwartung: einige Minuten.
- [ ] Prüfen, dass der Miner `mining.set_difficulty` mitten im Betrieb annimmt, ohne neu zu verbinden oder Shares zu verlieren (Ablehnungsgrund `low-difficulty` direkt nach einer Änderung darf höchstens kurz auftreten).
- [ ] Miner trennen und wieder verbinden: Er sollte die zuletzt gelernte Difficulty zurückbekommen.
- [ ] `mining.suggest_difficulty`: Sendet dein Miner einen Vorschlag? Wird er als Startwert übernommen?
- [ ] Mit mehreren unterschiedlich schnellen Minern gleichzeitig: Jeder bekommt seine eigene Difficulty, Änderungen betreffen nur den jeweiligen Miner.
- [ ] Hashrate-Einbruch beobachten (Miner kurz drosseln oder anhalten): Wie lange bis die Difficulty sinkt? Erwartung: einige Minuten bis ca. 15 Minuten.

## Phase 10 – Miner-Verwaltung
- [ ] Zwei oder mehr echte Miner anschließen: Jeder erscheint automatisch mit Workername, IP, Gerätekennung und Status `online`.
- [ ] Nach 5–10 Minuten: Hashrate (5 min, 15 min) mit der Anzeige des Miners vergleichen. Abweichung über 30 % bitte mit Share-Zahl und `rel_error` melden.
- [ ] Miner ausschalten: Status wird `offline`, `disconnects` steigt, Grund notieren (`eof`, `timeout`, …). Wieder einschalten: Zähler bleiben erhalten, `connects` steigt.
- [ ] Mehrere Geräte mit **gleichem Workernamen**: Werden sie wie erwartet zu einem Miner zusammengefasst? (Falls unerwünscht, bitte melden.)
- [ ] Falsches Passwort/ungültiger Benutzername an einem Miner: Der Versuch erscheint in den Verbindungsversuchen.
- [ ] Prüfen, dass `silent` auftritt, wenn ein Miner verbunden ist, aber hängt (z. B. Hashboard ausgefallen).
- [ ] Einen Miner mit sehr hoher Difficulty betreiben (wenige Shares): Hashrate bleibt leer statt unsinnig hoch.

## Phase 11 – Backend und Datenbank
- [ ] **Rauchtest der FastAPI-Schicht (nicht ausgeführt):** `pip install fastapi httpx uvicorn`, dann im Projektordner `python scripts/smoke_api.py`. Erwartung: nur Zeilen mit `OK`, am Ende „Alles in Ordnung". Bei einem `FEHLER` bitte die Ausgabe schicken.
- [ ] Pool starten (Phase 15, Docker) und das Dashboard ohne Anmeldung öffnen; oben rechts steht „DeepDance PPC Solo Node“ mit Logo, in der Fußzeile der Hinweis „kein Passwort“.
- [ ] Host-/Origin-Schutz: `curl -H 'Host: evil.example.com' http://<IP>:8780/api/overview` liefert 403; mit der IP-Adresse 200.
- [ ] Auszahladresse setzen, dann ändern: Ohne Bestätigung muss die Änderung abgelehnt werden. Mit Bestätigung gilt sie sofort und der Miner bekommt einen neuen Job.
- [ ] Ohne gesetzte Auszahladresse darf ein angeschlossener Miner **keinen Job** bekommen.
- [ ] Neustart des `pool`-Containers: Einstellungen, Miner-Zähler, Blockverlauf bleiben erhalten, Miner verbinden sich neu.
- [ ] Datenbank-Backup erstellen und wiederherstellen.
- [ ] Pi: Während der Pool läuft `docker stats` beobachten (RAM des `pool`-Containers) und notieren.
- [ ] Umbrel: Läuft das Dashboard im Rahmen der Umbrel-Oberfläche (iframe)? Falls es leer bleibt, `FRAME_ANCESTORS` auf die Umbrel-Adresse setzen und melden.
- [ ] Hinter Umbrel oder einem Proxy: `TRUST_PROXY=1` nur setzen, wenn der Proxy `X-Forwarded-For` selbst setzt, sonst sieht der Pool nur die Proxy-IP.

## Phase 12 – Dashboard
- [ ] Im Ordner `frontend/`: `npm install`, dann `npm run typecheck` (mit den echten `@types/react`), `npm test`, `npm run build`. Erwartung: alles ohne Fehler. Bei Typfehlern bitte die Ausgabe schicken (hier lief `tsc` nur mit einer Mini-Typdatei).
- [ ] Browser-Test mit Playwright: `npm run build`, dann `npm run e2e` (braucht `playwright` und Chromium sowie Python 3.11+). Erwartung: „14 von 14 Browser-Tests bestanden".
- [ ] Live-Updates: Im Dashboard oben rechts muss „Live" stehen (WebSocket). Steht dort „Aktualisierung per Abfrage", läuft der WebSocket nicht (Proxy/Umbrel?) – bitte melden. Die Daten aktualisieren sich dann trotzdem alle 10 Sekunden.
- [ ] Auszahladresse im Dashboard (Einstellungen) eintragen; es gibt keine Ersteinrichtung mehr.
- [ ] Dashboard auf dem Smartphone öffnen: keine waagerechte Scrollleiste, Tabellen seitlich wischbar.
- [ ] Auszahladresse ändern: Bestätigungsdialog zeigt alte und neue Adresse; eine falsche Adresse (anderes Netz) wird abgelehnt.

## Phase 14 – Blockfindung gegen echten Core (wichtigster Test)
- [x] **Mainnet-Proposal bestanden am 2026-12-03 (Pi 5, Core 0.15.2, Höhe 904479):** `python - --address <Adresse> < scripts/mainnet_proposal_check.py` im Pool-Container. Block ohne und mit Witness-Commitment: GUELTIG; falsche Merkle-Wurzel (`bad-txnmrklroot`) und falscher Vorgänger abgelehnt. Wiederholt mit Pool-Code 0.2.2 (Höhe 904484): Der Pool erkennt `!segwit` jetzt selbst (Witness-Commitment im Block: ja), Block GUELTIG. Nicht geprüft: Proof-of-Work (kein echter Fund), Vorlagen mit Transaktionen (war 0).
- [ ] Das Skript wiederholen, sobald die Vorlage Transaktionen enthält, besonders SegWit-Transaktionen (dann steht `Transaktionen` > 0 in der ersten Zeile).
- [x] **Bestanden am 2026-12-03 (Raspberry Pi 5, Peercoin Core 0.15.2, Regtest, Pool-Code 0.2.0 + Korrektur aus 0.2.1):** `ERGEBNIS: ALLES IN ORDNUNG`, 3 von 3 Blöcken von der echten Node angenommen (Hash, Höhe, Nonce, nBits, Merkle-Wurzel, Zeit, Hauptkette, Auszahlungsskript). Der erste Lauf mit 0.2.0 ergab `unexpected-witness` (SegWit nicht aktiv, siehe CHANGELOG 0.2.1). Grenzen: Regtest-Target (trivial), leere Blöcke ohne Transaktionen, nicht Mainnet. Ursprüngliche Anleitung: Peercoin Core 0.15.2ppc im Regtest starten und `python scripts/regtest_e2e.py --rpc-url http://127.0.0.1:PORT/ --rpc-user USER --rpc-password PASS --blocks 3` ausführen (siehe `docs/14-testumgebung.md`). Erwartung: `ERGEBNIS: ALLES IN ORDNUNG`. Bei `FEHLER` die komplette Ausgabe und das `debug.log` der Node schicken. **Erst danach darf der Mining-Teil „produktionsreif" heißen.**
- [ ] Zusätzlich im Regtest: `python -m ppcpool.testminer --port PORT --user ADRESSE.w1 --scenario all` gegen den laufenden Pool. Szenarien `share`/`low-difficulty` melden dort „übersprungen" (zu weiches Regtest-Target) – das ist erwartet.
- [ ] Ob `generatetoaddress` im Regtest gültige Peercoin-PoW-Blöcke erzeugt, ist offen; zum Vergleich einen Block damit erzeugen und `getblockheader` ansehen.

## Phase 15 – Docker
- [ ] `cp .env.example .env`, die vier `PEERCOIN_*`-Werte eintragen (siehe `peercoin-node/versions.env.example`), dann `docker compose up -d --build`. Erwartung: beide Images bauen ohne Fehler (`docker compose build`). Bei einem Fehler die Ausgabe schicken.
- [ ] `docker compose ps`: `node` und `pool` müssen nach ca. 2 Minuten `healthy` sein (Node-Warmup kann länger dauern).
- [ ] `docker compose exec pool id` muss UID 1500 zeigen; `docker compose logs node | head` darf keine Rechte-Fehler auf `/data` oder `/secrets` enthalten.
- [ ] RPC darf von außen nicht erreichbar sein: `nc -zv <IP-des-Geraets> 9902` muss fehlschlagen.
- [ ] Neustart-Test: `docker compose restart` und danach `docker compose down && docker compose up -d`. Blockchain und Einstellungen müssen erhalten bleiben (kein erneuter Download, Login funktioniert).
- [ ] ARM64: `docker buildx build --platform linux/arm64 .` (auf dem Pi direkt `docker compose build`).

## Phase 16 – Raspberry Pi 5
- [ ] Installation nach `docs/16-raspberry-pi.md`, danach `sh scripts/pi_check.sh pi-bericht.txt` und den Bericht schicken.
- [ ] Dauer der ersten Synchronisierung notieren (Beginn/Ende, SSD oder nicht).
- [ ] 7 Tage Dauerbetrieb mit einem Miner, danach Bericht erneut erzeugen und mit dem ersten vergleichen (RAM, Neustarts, Datenbankgröße).
- [ ] Stromausfall-Test (Stecker ziehen): alles kommt ohne neue Synchronisierung zurück.

## Phase 17 – 5tratumOS
- [ ] Gibt es in 5tratumOS eine Möglichkeit, einen Community-/Custom-Store per GitHub-URL hinzuzufügen? Wenn ja: Store aus `docs/18-umbrel.md` hinzufügen und die App installieren; Fehler/Verhalten melden. Wenn nein: kurze Rückmeldung (dann ist der Weg über Raspberry Pi OS zu wählen).

## Phase 18 – Umbrel
- [ ] Store-Repository erzeugen und in umbrelOS hinzufügen (`docs/18-umbrel.md`), App installieren (ARM64 und, falls möglich, AMD64).
- [ ] Prüfen: Dashboard öffnet sich über Umbrel (WebSocket „Live" statt „Aktualisierung per Abfrage"), Datenordner sind beschreibbar (`docker logs` der App ohne Rechtefehler), nach Neustart des Geräts startet alles von selbst.
- [ ] Update einer zweiten Version einspielen: Blockchain, Einstellungen, Blockhistorie bleiben erhalten.

## Phase 19 – GitHub
- [ ] Repository `peercoin-solo-pool` anlegen, Code hochladen; die Peercoin-Download-Werte stehen in `peercoin-node/versions.env`.
- [ ] Erster Lauf von `ci.yml`, `docker.yml`, `security.yml`: Fehler melden. (Insbesondere erster echter Lauf von `scripts/smoke_api.py` mit FastAPI.)
- [ ] `cd frontend && npm install`, erzeugte `package-lock.json` einchecken, im Dockerfile `npm install` durch `npm ci` ersetzen.
- [ ] Lizenzen mit `pip-licenses` und `npx license-checker --production` gegen `docs/19-lizenzen-abhaengigkeiten.md` prüfen.
- [ ] Tag `v0.1.0` setzen und Release-Workflow beobachten.

## Im Mainnet gemeldet (Betreiber, Stand 2026-12-20)
- [x] Pool bekommt Jobs von der Node (der frühere Fehler „no jobs/no template“ ist weg), Diagnose-Tab grün. Quelle: Meldung des Betreibers im Chat („alles erledigt und grün“), **ohne Logs, Messwerte oder Fotos**; von uns nicht nachgeprüft.
- **Kein Blockfund** gemeldet. Ein Dauertest (mehrere Tage, Neustarts, Node im Rückstand) ist nicht belegt. Der Pool bleibt **nicht produktionsreif freigegeben**.
