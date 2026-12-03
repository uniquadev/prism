---
description: "prism_collective_core: il core collettivo di PRISM, parametrizzato per porta."
---

# `prism_collective_core`

`prism_collective_core` è il confine di composizione indipendente dalla
produzione. Classifica i frame delle porte fisiche e collega i percorsi SINGLE
di controllo, riduzione e risultato, senza incorporare un'interfaccia della shell
dell'FPGA.

## Contratti

- **Stream AXI di ingresso per porta:** accettano frame Ethernet completi dall'adattatore di deployment.
- **Stream AXI di uscita per porta:** pubblicano frame CONTROL o RESULT completi e la loro lunghezza logica in byte.
- **Configurazione locale:** riceve il vettore dei MAC locali e il bit di abilitazione delle estensioni di laboratorio.
- **Base dei tempi:** espone `millisecond_tick` al confine del wrapper; questa implementazione SINGLE non lo usa ancora per la gestione dei lease.
- **Parametri di build:** scelgono da una a otto porte fisiche da 512 bit e l'MTU del link
  (vedi [3.3 Parametri](../../4.parameters.md)); i test usano una e due porte.

## Comportamento del contratto

- Instrada i CONTROL ammessi al motore del ciclo di vita, e i DATA di tutte le
  porte configurate al contesto SINGLE attivo.
- Tiene separata l'identità logica dell'endpoint dalla porta fisica di ingresso,
  quindi più binding di rank possono condividere una porta se configurati
  esplicitamente.
- Blocca un frame di uscita fino a `tlast`, multiplexando risposte di controllo e
  risultati sotto backpressure.
- Non inoltra traffico Ethernet arbitrario e non implementa un nodo INTERNAL.
- Lascia la generazione dei clock, la sincronizzazione del reset e l'adattamento
  al bus della shell al wrapper di integrazione.

## Moduli e concetti collegati

- [`prism_u280_top`](prism_u280_top.md)
- [`prism_single_control_plane`](prism_single_control_plane.md)
- [`prism_single_data_receiver`](prism_single_data_receiver.md)
- [`prism_single_native_stream_egress`](prism_single_native_stream_egress.md)
- [Contratti del datapath](../datapath-contracts.md)
