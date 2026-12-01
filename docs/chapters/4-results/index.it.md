---
description: "Risultati di PRISM: throughput e latenza in simulazione e sulla Alveo U280, risparmio di traffico e risorse FPGA."
---

# 4. Risultati

La valutazione affronta quattro domande: quanto rapidamente il nodo SINGLE
esegue una collettiva, se gli stessi risultati valgono su una scheda reale,
quanto traffico richiede un risultato esatto e quante risorse FPGA occupa il
core attuale. Queste pagine raccolgono le misure e le figure del
capitolo di valutazione della tesi.

<div class="results-highlights" markdown="1">

<div class="results-highlight" markdown="1">

<span class="results-highlight__label">Simulazione RTL</span>
<span class="results-highlight__value">≥ 100 Gbit/s</span>

Su ogni ingresso e ogni uscita del profilo U280, per tutte le 24 coppie di
formati; il flusso più lento, DATA FP32, sostiene 100,98 Gbit/s.

[Prestazioni →](performance.md#velocita-di-linea-del-profilo-u280)

</div>

<div class="results-highlight" markdown="1">

<span class="results-highlight__label">Scheda U280</span>
<span class="results-highlight__value">80 / 80 corrette</span>

Le stesse riduzioni su una Alveo U280 reale a 250 MHz, con i frame RESULT
vicini alla velocità di linea di 100 Gbit/s.

[Prestazioni →](performance.md#sulla-scheda-u280)

</div>

<div class="results-highlight" markdown="1">

<span class="results-highlight__label">Stima software</span>
<span class="results-highlight__value">87,2–93,4%</span>

Riduzione dei byte dei frame RESULT con AUTO + compressione adattiva rispetto
al Kulisch uniforme, nei quattro vettori valutati.

[Traffico →](traffic.md)

</div>

<div class="results-highlight" markdown="1">

<span class="results-highlight__label">Implementazione FPGA</span>
<span class="results-highlight__value">40,48% LUT</span>

Occupazione post-route della build a una porta per la scheda U280, che rispetta
i vincoli di timing a 250 MHz con una stima di 13,5 W sul chip.

[Implementazione →](resources.md)

</div>

</div>

## Come leggere i risultati

| Sezione | Contenuto |
| --- | --- |
| [Prestazioni](performance.md) | Throughput DATA e RESULT, tempo di risposta AllReduce, latenza dell'ultimo contributo, velocità di linea del profilo U280 e le stesse riduzioni in simulazione e sulla scheda. |
| [Traffico](traffic.md) | Risparmio di pacchetti con AUTO e compressione dei superaccumulatori nei diversi carichi. |
| [Implementazione](resources.md) | Timing, placement, occupazione e potenza della build per la scheda U280. |

Le prestazioni provengono dalla simulazione RTL e, nell'ultima sezione della
loro pagina, da una scheda reale. La compressione è uno studio software di
un'estensione proposta per il protocollo. Le risorse provengono dai report di
implementazione FPGA. Ingresso a velocità di linea sulla scheda, potenza e
funzionamento multi-switch rientrano negli
[sviluppi hardware](../5-future-works/hardware.md).

I grafici sono quelli della tesi, disponibili qui in formato vettoriale
ingrandibile in italiano e inglese, più il bilancio di LUT e potenza della build
della scheda. Accanto a ogni figura sono riportate la
configurazione e le convenzioni di misura.
