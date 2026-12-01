---
description: "Sviluppi hardware di PRISM: ingresso a velocità di linea sulla U280 e datapath multi-switch."
---

# 5.1 Hardware

## Test sulla scheda

**Evidenze attuali.** La [build a una porta per la U280](../2-getting-started/u280.md)
rispetta i vincoli di timing a 250 MHz e funziona su una scheda reale di
CloudLab. Le stesse riduzioni, eseguite sul top della scheda simulato e sulla
scheda, danno risultati corretti in entrambi i casi, e la scheda invia i frame
RESULT vicino alla velocità di linea di 100 Gbit/s
([misure](../4-results/performance.md#sulla-scheda-u280)).

**Implementazione.**

- Inviare i DATA a velocità di linea da un generatore di pacchetti, come TRex o
  DPDK, invece che dall'host Python.
- Trovare la causa delle pause a metà raffica dell'uscita nativa e AUTO sulla
  scheda, che il top simulato non mostra.
- Costruire e provare la build con RS-FEC attivo; il bitstream pubblicato lo
  ha disattivato.

**Valutazione.** Misurare velocità in ingresso, latenza sulla scheda e potenza,
e confrontarle con la simulazione RTL.

## Multi-switch

**Evidenze attuali.** Il datapath integrato implementa lo scenario `SINGLE` con rank
direttamente collegati. Generazione e merge delle somme intermedie esatte e
trasmettitore `AUTO` tile-wide sono verificati in test RTL separati.

**Implementazione.** Integrare questi blocchi negli scenari multi-switch e aggiungere:

- inoltro e instradamento delle somme intermedie e dei risultati;
- affidabilità tra nodi adiacenti;
- svuotamento sicuro del traffico in volo durante la cancellazione;
- code di uscita virtuali e crossbar per un fabric di inoltro generale.

**Valutazione.** Verificare l'intera collettiva tra switch, incluse backpressure,
completamento e cancellazione. Misurare traffico delle somme intermedie e
prestazioni end-to-end per diverse configurazioni dell'albero.

La [documentazione dell'architettura](../3-architecture/2.pipeline.md) distingue
il percorso implementato dalle risorse di inoltro ancora da aggiungere.
