# Phase 1 – Technische Bestandsaufnahme

Referenz: **Peercoin Core v0.15.2** (`peercoin-0.15.2ppc.zip`), Lizenz MIT (`COPYING`).
Alle Aussagen unter „Verifiziert" stammen aus dem gelesenen Quellcode (Datei und Funktion jeweils genannt).
Alles, was nicht im Code geprüft wurde, steht unter „Offen" oder ist als **Hypothese** markiert.

Wichtig: Es wurde **nichts kompiliert und nichts ausgeführt**. Die Erkenntnisse sind Code-Lektüre, noch keine Testergebnisse.

---

## 1. Verifiziert: Blockformat

| Thema | Befund | Quelle |
|---|---|---|
| Header | 80 Byte: `nVersion`(int32), `hashPrevBlock`, `hashMerkleRoot`, `nTime`(u32), `nBits`(u32), `nNonce`(u32) | `primitives/block.h` |
| `nFlags` | Nur im Speicher/bei `SER_POSMARKER`, **nicht** im Hash und nicht im 80-Byte-Header | `block.h`, `block.cpp` (`GetHash` setzt `nFlags=0`) |
| Block-Hash | `SerializeHash` des Headers (Bitcoin-üblich SHA256d, Test gegen Core nötig) | `block.cpp` |
| Blockkörper | Header, `vtx`, **danach `vchBlockSig`** (Varint-Länge + Bytes) | `block.h` (`CBlock::SERIALIZE_METHODS`) |
| PoW-Block | Leere Signatur = ein abschließendes Byte `0x00` | siehe Abschnitt 4 |
| Header-Version | `CURRENT_VERSION = 6`. Blöcke mit Version < 6 werden nach Protokoll V15 abgelehnt (`bad-version`) | `block.h`, `validation.cpp` (`ContextualCheckBlockHeader`) |

## 2. Verifiziert: Transaktionen und Coinbase

- **Transaktionsversion 3 hat kein `nTime`-Feld** in der Serialisierung. Version < 3 hat `nTime` direkt nach der Version. Die Core-Vorlage nutzt Version 3 (`CURRENT_VERSION=3`). (`primitives/transaction.h`)
- Coinbase-Eingang: `prevout` null, `scriptSig = CScript() << nHeight << OP_0`. (`node/miner.cpp`, `CreateNewBlock`)
- `vout[0]` ist die Auszahlung. Bei aktivem SegWit hängt der Core einen `OP_RETURN`-Output mit Witness-Commitment (`6a24aa21a9ed` + 32 Byte) an `vout[1]`. (`validation.cpp`, `GenerateCoinbaseCommitment`)
- `submitblock` ergänzt einen fehlenden 32-Byte-Null-Witness-Nonce an der Coinbase selbst (`UpdateUncommittedBlockStructures`). Der Pool sollte ihn trotzdem explizit setzen.
- Die Vorlage erzeugt die Coinbase mit einem **Dummy-Script `OP_TRUE`**. Der Pool muss die echte Auszahlung selbst bauen.

## 3. Verifiziert: Einheiten, Belohnung, Gebühren

- **`COIN = 1.000.000`** (6 Dezimalstellen, nicht 10⁸). `CENT = 10.000`. (`consensus/amount.h`)
- Belohnung: `GetProofOfWorkReward(nBits, nTime)`. Sie **hängt vom Target (`nBits`) ab** (Näherung `(Limit/Subsidy)^4 ∝ powLimit/Target`), wird auf Cent abgerundet und ist bei aktivem Protokoll V10 auf **50 PPC** begrenzt. (`validation.cpp`)
- Prüfregel (`CheckBlock`): `Coinbase-Wert ≤ Reward − nCoinbaseCost`.
  - `nCoinbaseCost = 0`, solange `GetMinFee(coinbase) < PERKB_TX_FEE`.
  - `GetMinFee` ≈ `Bytes × 10` (ab 100 Byte). Praktisch: **Coinbase ≤ ca. 1000 Byte ⇒ keine Abzüge**; größere Coinbase mindert den erlaubten Wert.
- `getblocktemplate.coinbasevalue` ist nur die Belohnung (`vout[0].nValue` der Vorlage). **Transaktionsgebühren werden nicht aufaddiert.** Ein Pool darf `coinbasevalue` nicht um Gebühren erhöhen, sonst `bad-cb-amount`. Wohin die Gebühren fließen, wurde nicht geprüft.

## 4. Verifiziert: Blocksignatur bei PoW

`CheckBlockSignature` verlangt ein Pay-to-Pubkey-Script in `vtx[0].vout[0]` und eine Signatur. **Sie wird aber nur geprüft, wenn** `block.IsProofOfStake() || !IsBTC16BIPsEnabled(blockTime)` (`CheckBlock`, `validation.cpp`).

Folge: Für PoW-Blöcke nach Aktivierung von `IsBTC16BIPsEnabled` ist **keine Signatur nötig**. Auszahlung an eine normale Adresse (P2PKH, P2SH, Bech32) ist möglich, der Pool braucht keinen privaten Schlüssel. Der konkrete Mainnet-Zeitwert `nBTC16BIPsSwitchTime` wurde nicht ausgelesen (liegt weit in der Vergangenheit, SegWit-Höhe Mainnet 455470).

## 5. Verifiziert: Target und Difficulty

- `nBits` des Blocks muss **exakt** `GetNextTargetRequired(tip, isPoS)` entsprechen, sonst `bad-diffbits`. (`ContextualCheckBlockHeader`)
- PoW ab Protokoll V14: **ASERT**, Halbwertszeit 24 h, Soll-Abstand `nStakeTargetSpacing × 6` = **3600 s** auf Mainnet. Die Höhendifferenz zählt nur PoW-Blöcke. (`pow.cpp`)
- Die Berechnung nutzt die Zeit des **Tips**, nicht die `nTime` des Miners. `nBits` ändert sich also nur, wenn sich der Tip ändert (auch durch PoS-Blöcke).
- Mainnet `powLimit = 0x00000000ffffffff…ff`, `bnInitialHashTarget = 0x0000000000ffff…ff`. Das entspricht **nicht** Bitcoins `…ffff0000…`. (`kernel/chainparams.cpp`)
- `CheckProofOfWork`: Hash (als `uint256`) ≤ Target aus `nBits`; Target > 0, nicht negativ, nicht überlaufend, ≤ `powLimit`. (`pow.cpp`)

## 6. Verifiziert: Zeitregeln für Blöcke

(`ContextualCheckBlockHeader`, `MAX_FUTURE_BLOCK_TIME = 15 min`, ab Protokoll V09)

- `nTime` muss **größer als Median Time Past** sein.
- `nTime + 15 min` muss **≥ Zeit des Vorgängerblocks** sein.
- `nTime` darf höchstens **15 min** in der Zukunft liegen (relativ zur angepassten Node-Zeit).
- `getblocktemplate.mintime = MTP + 1`.

## 7. Verifiziert: RPC-Funktionen (Mining)

Vorhanden (`rpc/mining.cpp`): `getnetworkhashps`, `getnetworkghps` (Peercoin-spezifisch), `getmininginfo`, `getblocktemplate`, `submitblock`, `submitheader`, `generatetoaddress`, `generateblock`, `generatetodescriptor`, `estimatesmartfee`.
Weitere vorhanden: `getblockchaininfo`, `getnetworkinfo`, `getblockheader`, `getblock`, `getdifficulty`, `getbestblockhash`, `getpeerinfo`, `getconnectioncount`, `getrawtransaction`, `validateaddress` (`rpc/output_script.cpp`), `getaddressinfo` (nur Wallet).

### getblocktemplate
- **Pflichtparameter** `{"rules":["segwit"]}`, sonst Fehler.
- Auf Nicht-Testnetzen: Fehler, wenn **0 Peers** (`RPC_CLIENT_NOT_CONNECTED`) oder **Initial Block Download** (`RPC_CLIENT_IN_INITIAL_DOWNLOAD`).
- Template wird nur neu gebaut bei neuem Tip oder geänderter Mempool nach > 5 s.
- Felder: `version`, `rules`, `previousblockhash`, `transactions[data,txid,hash,fee,sigops,weight,depends]`, `coinbaseaux` (leer), `coinbasevalue`, `longpollid`, `target`, `mintime`, `mutable[time,transactions,prevblock]`, `noncerange`, `sigoplimit`, `sizelimit`, `weightlimit`, `curtime`, `bits`, `height`, `default_witness_commitment`.
- Long-Polling (`longpollid`) wird unterstützt.
- **Modus `proposal`** prüft einen kompletten Block gegen den Tip (`TestBlockValidity`, ohne PoW-Prüfung). Sehr nützlich für Tests und für Vorabprüfung.

### submitblock – Abweichung von Bitcoin
- Schlägt `CheckBlock()` fehl (u. a. falscher PoW-Hash, Merkle, Coinbase-Wert), wirft Peercoin einen **JSON-RPC-Fehler −100** („Block failed CheckBlock() function."). Der Grund steht nur im `debug.log` (`SubmitBlock: …`).
- Erfolgreich: Ergebnis `null`. Danach können Strings kommen: `"duplicate"`, `"duplicate-invalid"`, `"inconclusive"` oder ein Ablehngrund (z. B. `bad-diffbits`, `time-too-new`).
- `"inconclusive"` ist **kein Erfolg**; Status muss über `getblockheader`/`getbestblockhash` geklärt werden.

## 8. Verifiziert: Netzwerkparameter

| | Mainnet | Regtest |
|---|---|---|
| Base58 P2PKH / P2SH | 55 (`P…`) / 117 (`p…`) | 111 / 196 |
| Bech32-Präfix | `pc` | `pcrt` |
| Coinbase-Reife | **500** | 60 |
| `powLimit` | `00000000ffff…` | `7fff…` |
| Retargeting | ASERT (PoW) | **aus** (`fPowNoRetargeting`) |
| Peers für Mining nötig | ja | nein |
| SegWit-Höhe | 455470 | 0 |

- **Regtest existiert** und eignet sich für reproduzierbare Tests (leichtes Target). Ob `generatetoaddress` dort Peercoin-PoW-Blöcke korrekt erzeugt, ist **nicht ausgeführt** geprüft.
- **Coinbase-Reife 500**, nicht 520 (`consensus.nCoinbaseMaturity`, `consensus/tx_verify.cpp`). Die Zahl **520 kommt im Core-Code nicht vor**. Die Konstante `COINBASE_MATURITY = 100` in `consensus.h` ist Bitcoin-Erbe und wird nur in einer Mempool-Prüfung verwendet.

---

## 9. Hypothesen zur Blockfindung (AxePPC) – **nicht belegt**

Der AxePPC-Quellcode lag nicht vor. Die folgenden Punkte sind **Prüfkandidaten aus den Core-Regeln**, keine Diagnose.

1. `submitblock`-Fehler −100 wird nicht als Ablehnung erkannt (nur String-Antworten ausgewertet).
2. Netzwerk-Target aus Float-Difficulty oder `powLimit` statt aus `nBits` berechnet; Bitcoin-Diff-1 für die Netzwerk-Prüfung verwendet.
3. Coinbase-Wert falsch: Bitcoin-Halving, 10⁸ statt 10⁶ Einheiten, Gebühren aufaddiert, oder Coinbase > 1000 Byte (Wertabzug).
4. Coinbase mit falscher Transaktionsversion (Version < 3 braucht `nTime`) oder fehlendes Witness-Commitment.
5. Fehlendes abschließendes `0x00`-Byte (leere `vchBlockSig`) in der Blockserialisierung ⇒ „Block decode failed".
6. `getblocktemplate` ohne `rules:["segwit"]`; Jobs nach neuem Tip (auch PoS-Block) nicht verworfen; `nBits` vom alten Tip.
7. `nTime` außerhalb der Grenzen aus Abschnitt 6, Header-Version < 6.
8. Anzeige „Hash über Difficulty" bezieht sich auf **Share**-Difficulty, nicht auf das Netzwerk-Target.

## 10. Offen (noch nicht geprüft)

- ~~`GetDifficulty()`~~ **erledigt**, siehe Abschnitt 11. Offen bleibt nur die `getnetworkhashps`-Logik.
- Ausgabeformat von `validateaddress` / Script-Ableitung für Auszahlscript.
- ~~Testnet-Adresspräfixe~~ erledigt, siehe Abschnitt 12. Testnet-`powLimit` ist in `ppcpool/target.py` hinterlegt.
- Gebührenverbleib in `ConnectBlock`.
- Min/Max-Länge des Coinbase-`scriptSig` in Peercoin (`CheckTransaction`).
- Merkle-Root-Berechnung (Annahme: Bitcoin-Standard über `txid`).
- `nBTC16BIPsSwitchTime`, `nProtocolV14/15SwitchTime` (Zahlenwerte).
- **AxePPC/Aleppo-Quellcode**, **5tratumOS/AxeSuite**, **Umbrel-App-Spezifikation** und **Lizenzen** dieser Projekte (Abschnitt 2 des Auftrags): noch nicht untersucht.
- Alle Tests (Kompilierung, Regtest, Vergleich der Hashes mit Core).

---

## 11. Nachtrag: Difficulty-Anzeige und Ports (verifiziert)

Quelle: `rpc/blockchain.cpp` (`GetDifficulty`), `rpc/mining.cpp`, `chainparamsbase.cpp`, `kernel/chainparams.cpp`.

- `GetDifficulty` rechnet `0x0000ffff / (nBits-Mantisse)` mit Shift auf 29. Das entspricht **Bitcoins Diff-1-Referenz** (`nBits 0x1d00ffff`). Share-Difficulty der Miner und Netzwerk-Difficulty sind damit in derselben Einheit vergleichbar.
- **`getmininginfo.difficulty`** = `GetDifficulty(Tip, Tip)`, also die Difficulty des **letzten Blocks, auch wenn dieser ein PoS-Block ist**.
- **`getdifficulty`** liefert `proof-of-work` (letzter PoW-Block) und `proof-of-stake` (letzter PoS-Block) getrennt.
- Beide Werte beschreiben den **letzten** Block, nicht den als Nächstes geforderten. Das **Target für den nächsten PoW-Block** liefert nur `getblocktemplate` (`bits`, `target`).
- **Regel für den Pool:** Netzwerk-Target ausschließlich aus `bits`/`target` der aktuellen Vorlage. `getmininginfo.difficulty` und `getdifficulty` nur zur Anzeige, niemals zur Blockprüfung.
- Ports Mainnet: P2P **9901**, RPC **9902**. Testnet3: P2P 9903, RPC 9904.

## 12. Nachtrag (Phase 6): Coinbase und Adressen (verifiziert)

Quelle: `node/miner.cpp`, `primitives/transaction.h`, `consensus/tx_check.cpp`, `validation.cpp`, `kernel/chainparams.cpp`, `rpc/output_script.cpp`, `consensus/merkle.cpp`.

- Core baut die Coinbase mit `CMutableTransaction` (Version 3), Eingang `prevout.SetNull()`, `scriptSig = CScript() << nHeight << OP_0`, `vout[0]` = Auszahlscript mit der Belohnung. Das Witness-Commitment wird danach als **weiterer Ausgang** angehängt (Wert 0, `6a24aa21a9ed` + 32 Byte).
- Serialisierung: `Version | [nTime nur bei Version < 3] | [00 Flags] | vin | vout | [Witness] | nLockTime`. Beim Einlesen setzt der Core `nTime = 0` bei Version ≥ 3.
- `CheckTransaction`: Coinbase-`scriptSig` muss 2–100 Byte lang sein (`bad-cb-length`).
- BIP34: `scriptSig` muss mit `CScript() << nHeight` beginnen (`bad-cb-height`), ab Protokoll V06 und Blockversion ≥ 2.
- `CScript::push_int64`: `-1`, `1..16` als `OP_N`, `0` als `OP_0`, sonst Daten-Push der minimalen `CScriptNum`.
- Adress-Präfixe: Testnet P2PKH 111, P2SH 196, Bech32 `tpc`. Regtest 111/196/`pcrt`. Mainnet 55/117/`pc`.
- `validateaddress` liefert `isvalid`, `address`, `scriptPubKey` (Hex), `isscript`, `iswitness`, bei Witness zusätzlich `witness_version` und `witness_program`.
- Merkle: Standard (`ComputeMerkleRoot`, Blätter = txid, bei ungerader Anzahl letztes Element verdoppeln).
- **Beobachtung `bad-tx-time`:** Die Prüfung „Blockzeit früher als Transaktionszeit" steht in `CheckBlock` hinter einem `return` und ist unerreichbar. Unsere Job-`ntime` liegt ohnehin nie unter dem `curtime` der Vorlage, und dieses ist nach `CreateNewBlock` mindestens so groß wie die größte Transaktionszeit.

## 13. Nachtrag (Phase 7): Genesis-Referenzdaten (verifiziert)

Quelle: `kernel/chainparams.cpp` (`CreateGenesisBlock`, `assert`-Zeilen), Core 0.15.2.

| Netz | `nTime` | `nNonce` | `nBits` | Block-Hash (Anzeige) |
|---|---|---|---|---|
| Mainnet | 1345084287 | 2179302059 | `0x1d00ffff` | `0000000032fe677166d54963b62a4677d8957e87c508eaa4fd7eb1c880cd27e3` |
| Testnet / Regtest | 1345090000 | 122894938 | `0x1d0fffff` | `00000001f757bb737f6596503e17cd17b0658ce630cc727c0cca81aec47c9f06` |

Gemeinsam: Version 1, `hashPrevBlock` null, Merkle-Wurzel `3c2d8f85fab4d17aac558cc648a1a58acff0de6deb890c29985690052c5993c2`. Die Genesis-Transaktion hat Version 1 mit `nTime` 1345083810. Diese Werte dienen als unabhängige Testvektoren für Header-Aufbau und SHA256d (`tests/test_header.py`).

## 14. Nachtrag (Phase 8): Einreichung und Reife (verifiziert)

Quelle: `rpc/mining.cpp` (`submitblock`), `rpc/blockchain.cpp` (`getblockheader`), `consensus/tx_verify.cpp`, `wallet/wallet.cpp`, `qt/transactiondesc.cpp`.

- `submitblock`: Decode-Fehler → −22 („Block decode failed" bzw. „Block does not start with a coinbase"). Bekannter Block → `"duplicate"` oder `"duplicate-invalid"`. `CheckBlock(…, fCheckPOW=true, fCheckMerkleRoot=true, fCheckSignature=false)` fehlgeschlagen → **−100**, Grund nur im Log (`SubmitBlock: …`). Danach `ProcessNewBlock`: nicht neu und angenommen → `"duplicate"`; Status nicht gemeldet → `"inconclusive"`; sonst BIP22-Ergebnis (`null` bei gültig).
- `getblockheader` meldet `confirmations` (−1 = nicht in der besten Kette) und `height`; unbekannter Hash → Fehler −5 „Block not found".
- Reife: Konsens `nSpendHeight − coin.nHeight < nCoinbaseMaturity` ⇒ unreif (500 auf Mainnet). Wallet und GUI zeigen `nCoinbaseMaturity + 1 − Tiefe`, also reif ab 501 Bestätigungen. **Die Zahl 520 kommt im Code nicht vor.** Das gilt für Coinbase und Coinstake.
