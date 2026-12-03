---
description: "prism_single_control_plane: STAGE, COMMIT e rilascio di un'operazione collettiva PRISM."
---

# `prism_single_control_plane`

`prism_single_control_plane` gestisce il ciclo di vita CONTROL in banda, con un
solo contesto, per il core SINGLE attuale. Non è un motore generale di gestione
degli alberi.

## Contratti

- **Stream AXI di CONTROL:** riceve frame completi dal router per classe di frame.
- **Uscita del contesto:** pubblica un contesto installato e validato solo dopo
  `STAGE`, e lo attiva con `COMMIT`.
- **Stream AXI di risposta:** restituisce lo stato dei comandi di configurazione.

## Comportamento del contratto

- Valida lunghezza del frame, campi del contesto, tupla aritmetica, binding degli
  endpoint, MTU e limiti di risorse prima di qualsiasi cambiamento di stato.
- Restituisce lo stato del comando di configurazione validato. I retry e le
  ritrasmissioni di CONTROL sono fuori dal flusso di esperimento SINGLE.
- Completa e rilascia una sola operazione; un generation più alto può riusare il
  suo slot. L'interfaccia attuale non prevede la scadenza dei lease da
  `millisecond_tick`.

## Moduli e concetti collegati

- [`prism_collective_core`](prism_collective_core.md)
- [Ciclo di vita del protocollo](../../1.protocol.md#configurazione-in-banda)
