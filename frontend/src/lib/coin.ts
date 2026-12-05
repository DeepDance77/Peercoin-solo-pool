export const COIN = {
  name: "Peercoin (PPC)",
  addressExample: "P… oder pc1…",
  payoutHelp: "Form: Peercoin-Adresse ohne Vorsatz, z. B. P… (Standardadresse) oder pc1… (Bech32). Die Adresse muss zum Mainnet passen.",
  minerUserHelp: "Im Miner als Benutzername: <Adresse>.<Workername>. Der Pool zahlt immer an die im Dashboard hinterlegte Adresse.",
  algoNote: "SHA-256-basierte Node: Sie arbeitet mit dem SHA-256-Verfahren (doppeltes SHA-256, „SHA256d“). Dein Miner muss dieses Verfahren beherrschen.",
  feeNote: "Es gibt keine Pool-Gebühr: Die Belohnung eines gefundenen Blocks geht vollständig an deine Auszahlungsadresse.",
} as const;
