---
description: "prism_single_native_stream_egress: lettura del risultato e generazione dei frame RESULT in PRISM."
---

# `prism_single_native_stream_egress`

`prism_single_native_stream_egress` legge lo stato SINGLE completato, conserva i
valori nativi arrotondati e invia i frame RESULT in NumberGroup ai binding dei rank
installati. Il Kulisch fisso può scegliere un'uscita INT8, FP16, BF16 o FP32; le
policy arrotondate selezionano FP32.

## Contratti

- **Porta di lettura aritmetica:** legge intervalli completi di sedici lane in ordine di vettore.
- **Uscita AXI:** emette un frame completo alla volta, con la sua porta fisica di
  uscita e la lunghezza logica in byte.

## Comportamento del contratto

- Conserva al massimo 4096 valori arrotondati (16 KiB in FP32), così i formati
  RESULT nativi possono essere impacchettati a line rate.
- Impacchetta il vettore conservato in NumberGroup locali al pacchetto, con l'MTU
  configurato, senza limitare a vettori più corti i formati RESULT più stretti.
- Reduce invia solo alla destinazione installata esplicitamente; AllReduce invia ai
  binding di risultato installati.
- Termina dopo la trasmissione ai destinatari selezionati; la conferma di consegna
  è fuori dall'implementazione SINGLE.

## Moduli e concetti collegati

- [Contratti del datapath](../datapath-contracts.md)
