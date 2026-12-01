# Phase 3 – Peercoin-Node-Integration

Stand: Code geschrieben, **per Simulation getestet** (40 Unit-Tests). Der Container wurde **nicht gebaut**, ein echter `peercoind` wurde **nicht gestartet**.

## Bestandteile
| Datei | Zweck |
|---|---|
| `peercoin-node/Dockerfile` | Offizielles Release-Binary (amd64/arm64), SHA256-Prüfung, Nutzer UID 1500, `tini`, Healthcheck |
| `peercoin-node/entrypoint.sh` | Erzeugt RPC-Zugangsdaten, schreibt `peercoin.conf`, startet `peercoind` |
| `peercoin-node/healthcheck.sh` | Gesund, wenn RPC antwortet; Warmup (−28) gilt als gesund |
| `peercoin-node/versions.env.example` | URL und SHA256 der Release-Dateien (vom Betreiber auszufüllen) |
| `common/ppccommon/rpc.py` | RPC-Client mit Behandlung von HTTP 401, −28 (Warmup) und −100 (`submitblock`) |
| `common/ppccommon/units.py` | PPC-Einheiten (`COIN = 1.000.000`) |
| `backend/app/node_status.py` | Statusabfrage für das Dashboard |

## Sicherheit (geprüft im Trockenlauf)
- Zufälliges RPC-Passwort (64 Hex-Zeichen), nur in `/secrets/node-rpc.env` (Modus 0600).
- `peercoin.conf` enthält nur den gesalzenen `rpcauth`-Hash (HMAC-SHA256 nach Core-Verfahren), nie das Passwort. Datei ebenfalls 0600.
- Passwort bleibt über Neustarts stabil, der Salt wechselt bei jedem Start.
- Eingaben (`RPC_ALLOW_IP`, Zahlen, Netzwerk) werden validiert, Zeilenumbrüche und Zusatzargumente werden abgelehnt.
- Wallet ist abgeschaltet (`disablewallet=1`): keine privaten Schlüssel auf der Node.
- Der RPC-Port 9902 wird nie veröffentlicht (nur interne Docker-Netze, Phase 15).
- Der Healthcheck übergibt das Passwort per stdin, nicht per Kommandozeile.

## Einstellungen (Umgebungsvariablen)
`PEERCOIN_NETWORK` (main/test/regtest), `DBCACHE_MB` (Standard 300), `MAX_CONNECTIONS` (40), `PRUNE_MB` (0 = aus), `RPC_ALLOW_IP` (komma-getrennte Netze, Standard `172.16.0.0/12,192.168.0.0/16,10.0.0.0/8`: die privaten Docker-Netze; der RPC-Port wird ohnehin nicht veröffentlicht).

## Node-Status im Dashboard
`fetch_node_status` liefert: Status (offline, auth_error, starting, syncing, no_peers, synced), Blockhöhe, Header, Sync in Prozent (Core-**Schätzung**), Peers, Version, Datengröße, letzter Block samt Typ (PoW/PoS) und Alter, Warnungen, sowie `mining_ready`.

- **Drei Difficulty-Werte werden getrennt gehalten:** Difficulty des letzten Blocks (`difficulty_tip`, kann PoS sein), letzter PoW-Block und letzter PoS-Block. Nichts davon ist das Target des nächsten PoW-Blocks.
- `next_bits`, `next_target` und `pow_reward_units` sind bewusst `None`. Sie liefert ab Phase 4 der Vorlagen-Manager des Stratum-Servers (siehe `04-rpc-vorlagen.md`); die Weitergabe ans Dashboard folgt in Phase 11. Sie werden nicht erfunden.
- `network_hashps` ist die Schätzung des Core, ihre Zuverlässigkeit ist ungeprüft und wird im Dashboard als Schätzwert gekennzeichnet.
- `mining_ready` folgt den Core-Regeln: Peers und Sync werden nur auf Mainnet verlangt.

## Offen
- Standard für Pruning (Phase 3 sollte die Kettengröße messen; das geht nur mit echter Node, siehe `LIVE-CHECKS.md`).
- Echter Build, Sync und Neustart-Persistenz (Phase 15/16).

## Raspberry Pi 5: `-nominting` (gemessen)
Auf einem Raspberry Pi 5 (arm64, 16-KB-Speicherseiten) stürzte `peercoind` 0.15.2 mit `-disablewallet` unmittelbar nach `ThreadStakeMinter started` mit Exit-Code 139 (Segmentation Fault) ab. Ein Wegwerf-Test mit `-nominting` lief stabil, derselbe Test ohne den Schalter stürzte ab. Der Entrypoint setzt `-nominting` deshalb immer (der Pool stakt nicht und hat keine Wallet). Die eigentliche Ursache im Core ist nicht analysiert.
