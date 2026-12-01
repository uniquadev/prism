---
description: "Timing, placement, occupazione e potenza della build PRISM per la Alveo U280 a 250 MHz."
---

# 4.3 Implementazione

I dati provengono dall'implementazione **post-route con Vivado 2022.1** della
build per la scheda U280 della release v1.1.0 (`make u280 RS_FEC=off`): il core SINGLE con
**una porta e quattro banchi Kulisch a 280 bit**, senza il percorso FP32 di
arrivo, dietro il sottosistema CMAC e il packet adapter della shell OpenNIC
(vedi [`prism_u280_top`](../3-architecture/4-modules/components/prism_u280_top.md)).

## Timing

Ogni percorso rispetta il periodo di 4 ns del clock a 250 MHz: margine di setup
peggiore **+0,042 ns**, margine di hold peggiore +0,003 ns e nessun endpoint in
violazione su 1,27 milioni. Il routing è stato fatto con un periodo più corto
di 0,060 ns, per conservare un po' di margine. Il bitstream è allegato alla
release v1.1.0 e [funziona su una scheda reale](performance.md#sulla-scheda-u280).

## Placement

La U280 è formata da tre die, detti *super logic region* (SLR). Il progetto
occupa SLR1 e SLR2; SLR0, accanto alla HBM, resta vuota. Il percorso di uscita,
che classifica i risultati, forma i gruppi AUTO e scrive i frame RESULT, copre
la maggior parte dei due die. I segnali tra SLR1 e SLR2 usano 13.939 dei 23.040
collegamenti disponibili su quel confine (61%).

<figure id="fig-u280-placement" class="results-figure" markdown="span">

![Vista del dispositivo in Vivado della build U280 piazzata, colorata per blocco.](../../assets/images/evaluation/u280_placement-it.svg){ loading=lazy }

<figcaption>Checkpoint instradato della v1.0.0 nella vista del dispositivo di
Vivado; la v1.1.0 ne mantiene il floorplan. SLR2 è in alto; il CMAC pilota la QSFP0 dal bordo sinistro di SLR2;
SLR0 non è usata.</figcaption>
</figure>

## Occupazione

| Risorsa | Build della scheda | Core | Dispositivo | SLR1 | SLR2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| CLB LUT | 527.764 | 517.780 | **40,48%** | 64,96% | 57,21% |
| Registri CLB | 544.014 | 510.278 | 20,86% | 39,36% | 23,61% |
| Tile BRAM | 281 | 263,5 | 13,94% | 39,36% | 2,46% |
| DSP | 6 | 6 | 0,07% | 0,20% | 0,00% |

Il percorso di uscita usa il 68% delle LUT, l'aritmetica esatta (banchi e
arrotondamento finale) il 26%, ricezione e controllo il 4%, e il sottosistema
CMAC con il packet adapter circa 10.000 LUT, cioè il 2%.

## Potenza

La stima vectorless di Vivado della potenza on-chip è **13,5 W**: 10,0 W
dinamici e 3,4 W statici, con la giunzione a 30,9 °C. Il core vale 6,5 W e la
porta 100G 3,4 W, di cui 2,3 W per i suoi quattro transceiver da 25 Gbit/s. La
sola distribuzione del clock costa 3,8 W, più della logica CLB (0,8 W).

<figure id="fig-u280-budget" class="results-figure" markdown="span">

![Quota di LUT per blocco e di potenza stimata sul chip per componente.](../../assets/images/evaluation/u280_budget-it.svg){ loading=lazy }

<figcaption>Quote di LUT per blocco della build della scheda e stima
vectorless della potenza di Vivado a 25 °C ambiente.</figcaption>
</figure>

## Ambito e limiti

- I dati riguardano la build della scheda; le
  [simulazioni di prestazioni a due porte](performance.md) usano una
  configurazione diversa, e la
  [velocità di linea di questo profilo](performance.md#velocita-di-linea-del-profilo-u280)
  è misurata a parte. Anche la larghezza di 280 bit dei banchi aritmetici
  differisce dalla rappresentazione Kulisch serializzata a 320 bit usata nel
  [confronto del traffico](traffic.md).
- Il timing chiude con poco margine: una piccola modifica del progetto o del
  flusso può lasciare una build completa sotto il vincolo (vedi
  [Alveo U280](../2-getting-started/u280.md)).
- Due porte superano gli stessi test di velocità in simulazione, ma
  richiedono 687.220 LUT dopo la sintesi e la loro lettura dei risultati
  attraversa i confini tra SLR più spesso di quanto i 23.040 collegamenti
  consentano. La lettura va modificata prima di poter piazzare due porte.
- Manca ancora un confronto d'area con un profilo FP32 equivalente.
- La tesi depositata riporta una revisione precedente del core standalone,
  con 682.704 LUT (52,37%).

Velocità e latenze sulla scheda sono in [4.1 Prestazioni](performance.md#sulla-scheda-u280);
la potenza sulla scheda rientra negli [sviluppi hardware](../5-future-works/hardware.md).

??? info "Provenienza del report"

    `utilization.rpt` e `timing_summary.rpt` della build che ha prodotto il
    bitstream v1.1.0, del 25 novembre 2026; occupazione gerarchica, uso per SLR
    e potenza da `report_utilization` e `report_power` sul suo checkpoint
    instradato. Valori, screenshot di Vivado e script dei grafici sono in
    `experiments/05-experiment-u280-release/`.

    SHA-256 del bitstream:
    `9c9340bfc08f3291baea2e91eef3832f3ec638a8f27ed878f1d2b525515b17b7`.
