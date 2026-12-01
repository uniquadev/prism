---
description: "Throughput e latenza di PRISM in simulazione RTL e le stesse riduzioni misurate su una Alveo U280 reale a 100 GbE."
---

# 4.1 Prestazioni

Il datapath SINGLE è valutato in simulazione RTL con periodo di 4 ns.
Throughput e tempo di risposta AllReduce usano due rank su porte separate;
la latenza dell'ultimo contributo usa otto rank su una porta full-duplex. Le
prime quattro sezioni usano il core a due porte con entrambi i percorsi
aritmetici. La [quinta](#velocita-di-linea-del-profilo-u280) ripete le misure
di velocità sul profilo U280 a una porta, e l'[ultima](#sulla-scheda-u280)
esegue il suo bitstream sulla scheda.

!!! info "Simulazione o scheda"

    Le prime cinque sezioni provengono dalla simulazione RTL del core, con un
    periodo di clock di 4 ns. Solo l'[ultima sezione](#sulla-scheda-u280) misura
    una Alveo U280 reale, accanto a una simulazione della stessa build della scheda.

## Throughput DATA

Con 4096 elementi per rank e accumulo Kulisch, INT8 raggiunge **13,65 miliardi
di elementi/s per porta**, rispetto ai **3,26 miliardi** di FP32. A velocità
simili in bit numerici, il numero di elementi cambia perché ogni beat contiene
più valori nei formati più stretti.

<figure id="fig-data-throughput" class="results-figure" markdown="span">

![Elementi DATA accettati al secondo per porta, distinti per formato di ingresso.](../../assets/images/evaluation/throughput_elements-it.svg){ loading=lazy }

<figcaption>Simulazione RTL. Due rank su porte separate, 4096 elementi per rank. I segmenti brevi
indicano il limite AXI ideale di 128 Gbit/s, convertito in elementi/s per ogni
larghezza di ingresso. Il throughput dei valori DATA esclude gli header.</figcaption>
</figure>

## Throughput RESULT

Con gli stessi ingressi FP32, il throughput aggregato dei frame raggiunge
**110,5 Gbit/s con AUTO**, 121,5 Gbit/s con uscita FP32 e 124,3 Gbit/s con uscita
Kulisch. La composizione dei pacchetti e la selezione del formato contribuiscono
alla differenza. Per valutare il traffico necessario a una collettiva occorre
anche considerare i byte totali, confrontati nella pagina [Traffico](traffic.md).

<figure id="fig-result-throughput" class="results-figure" markdown="span">

![Throughput aggregato dei frame RESULT con uscita AUTO, FP32 e Kulisch.](../../assets/images/evaluation/throughput_result-it.svg){ loading=lazy }

<figcaption>Simulazione RTL. Due rank, 4096 elementi FP32 per rank, accumulo Kulisch. Il throughput
conteggia tutti i byte dei frame RESULT durante l'uscita, aggregati sulle due
porte. La linea di riferimento indica il limite AXI ideale usato nella tesi.</figcaption>
</figure>

## Tempo di risposta AllReduce

Il tempo di risposta include la configurazione e va dalla prima trasmissione
STAGE all'ultimo beat RESULT accettato dall'ultima destinazione. La configurazione
richiede 141 cicli. Con Kulisch il tempo totale passa da 196 cicli per 64 elementi
a 673 per 4096; FP32_ARRIVAL richiede rispettivamente 203 e 683 cicli. Per 4096
elementi corrispondono a **2,69 µs e 2,73 µs**, con il periodo assunto di 4 ns.

<figure id="fig-collective-response" class="results-figure" markdown="span">

![Tempo di risposta AllReduce in funzione della lunghezza del vettore, con accumulo Kulisch e FP32 in ordine d'arrivo.](../../assets/images/evaluation/response_by_length-it.svg){ loading=lazy }

<figcaption>Simulazione RTL. Due rank FP32, uscita AUTO. L'asse orizzontale
riporta le quattro lunghezze misurate (64, 256, 1024 e 4096) in scala
logaritmica.</figcaption>
</figure>

## Latenza dell'ultimo contributo

In questo caso i primi sette contributi sono già presenti. L'intervallo misurato
parte dall'ultimo beat DATA accettato dell'ottavo contributo e termina al primo
beat RESULT accettato in uscita.

Con ingressi FP32, Kulisch richiede **152 ns per 64 elementi** e **200 ns per
256**; FP32_ARRIVAL richiede 160 ns e 304 ns. L'accumulo Kulisch emette valori
Kulisch, mentre l'accumulo FP32 emette valori FP32. Ripetendo il precaricamento
con 128 e 256 cicli di attesa si ottengono le stesse latenze.

<figure id="fig-final-contribution" class="results-figure" markdown="span">

![Latenza dell'ultimo contributo per otto rank, vettori di 64 e 256 elementi e riferimento EPIC.](../../assets/images/evaluation/final_contribution_latency_8rank-it.svg){ loading=lazy }

<figcaption>Simulazione RTL. Otto rank su una porta full-duplex; periodo di 4 ns.
Il riferimento EPIC Mode-II in rosso è di circa 230 ns. La fonte non specifica
la lunghezza del vettore né il beat iniziale della misura.</figcaption>
</figure>

Lo [studio FPGA di EPIC](https://arxiv.org/html/2605.18683v2#appendix.K) riporta
quel riferimento per otto rank FP32 su Agilex. I dettagli mancanti e la diversa
piattaforma permettono soltanto un confronto di contesto.

## Velocità di linea del profilo U280

La [build rilasciata](resources.md) ha una porta, Kulisch a 280 bit in quattro
banchi esatti e nessun percorso FP32. Il suo requisito è **almeno 100 Gbit/s
su ogni ingresso e ogni uscita**, misurati per flusso dal primo all'ultimo
beat accettato. Il test usa due rank su una porta con 4096 elementi ciascuno,
per tutte le 24 coppie di quattro formati di ingresso e sei politiche di
uscita, e controlla ogni valore.

- Payload DATA: **103,70 Gbit/s** con INT8, 102,08 con FP16/BF16 e **100,98**
  con FP32, che richiede più frame e paga circa quattro cicli di ammissione
  per frame.
- Payload RESULT: **122,27 Gbit/s** per i risultati nativi e AUTO, 121,26 per
  Kulisch, qualunque sia il formato di ingresso.
- AUTO con pochi valori esatti tra risultati INT8, il caso più difficile in
  uscita: **103,97–126,18 Gbit/s** di byte dei frame su otto tile. Se tutti i
  valori di un tile stanno in un formato, il tile esce come un solo NumberGroup;
  pochi valori esatti lo dividono in più gruppi, ognuno con il suo header, e in
  ogni beat escono meno valori. Il più
  lento, con valori esatti nelle lane 16, 32 e 63, è il tile peggiore trovato
  da una ricerca esaustiva sui tile con al più quattro valori esatti.

Un collegamento 100 GbE porta al massimo 98,4 Gbit/s di byte dei frame con
frame da 1514 byte: in tutti i casi misurati il core è più veloce della sua
porta.

<figure id="fig-u280-line-rate" class="results-figure" markdown="span">

![Velocità sostenute per flusso del profilo U280 rispetto al requisito di 100 Gbit/s.](../../assets/images/evaluation/u280_line_rate-it.svg){ loading=lazy }

<figcaption>Simulazione RTL. Caso più lento misurato per ogni flusso: periodo di
4 ns, Kulisch a 280 bit, tutte le 24 coppie di formati. DATA e RESULT contano il
payload numerico; la barra AUTO sparsa conta i byte dei frame AXI del peggiore di
otto tile.</figcaption>
</figure>

## Sulla scheda U280

Le stesse riduzioni sono state eseguite sul top della scheda simulato e su una
Alveo U280 reale di CloudLab, con il bitstream stabile a 250 MHz. Due rank da
4096 elementi ciascuno vengono ridotti per otto coppie di formati; un solo host
fa da entrambi i rank e raggiunge la scheda attraverso la porta 100G dello
switch del cluster. La simulazione pilota le porte MAC di `prism_u280_top` al
ritmo di un MAC a 100G; la scheda esegue ogni riduzione dieci volte, cinque con
il clock dell'host e cinque con quello della scheda di rete dell'host. Lo
stesso codice verifica e misura entrambe.

- **Risultati.** Tutte le 8 riduzioni simulate e **tutte le 80 sulla scheda
  sono corrette**.
- **Velocità dei RESULT.** Al MAC simulato ogni raffica esce a velocità di
  linea. Sulla scheda le mediane sono **87–95 Gbit/s**, misurate con il clock
  hardware della ConnectX-5 dell'host. L'uscita Kulisch, 128 frame per
  riduzione, non scende mai sotto 93 Gbit/s. Le raffiche con uscita nativa o
  AUTO a volte si fermano una volta a metà, per uno o pochi microsecondi, e
  portano singole esecuzioni a 24–60 Gbit/s; la simulazione non mostra la
  pausa, e la sua causa è ancora aperta.
- **Latenza.** Dall'ultimo frame DATA al primo frame RESULT la scheda simulata
  impiega **0,7–0,8 µs** con uscita Kulisch o AUTO e **1,7 µs** con un
  formato nativo. Visto dall'host, lo stesso intervallo
  vale 11–17 µs: un frame CONTROL a cui la scheda risponde in 0,12 µs impiega
  9,3–9,8 µs per tornare all'host, quindi la maggior parte del tempo è stack
  dell'host e switch.
- **Velocità in ingresso.** L'host invia i DATA da Python e non può saturare
  la scheda: la velocità in ingresso sulla scheda non è misurata.

<figure id="fig-u280-board" class="results-figure" markdown="span">

![Velocità RESULT e tempo dall'ultimo DATA al primo RESULT per otto coppie di formati, top della scheda simulato e scheda U280.](../../assets/images/evaluation/u280_board-it.svg){ loading=lazy }

<figcaption>Scheda U280 e top della scheda simulato, stesse riduzioni: due rank
da 4096 elementi, 250 MHz. Rombi: top
della scheda simulato, tempi al MAC. Barre e punti: la scheda, mediane e
singole esecuzioni; velocità sul clock della NIC, tempi sul clock dell'host.
Tra parentesi: i frame RESULT per riduzione. Le velocità contano i byte dei
frame più preambolo, FCS e intervallo, quindi la velocità di linea è
100 Gbit/s; il MAC simulato muove 99 Gbit/s di beat e non ha intervalli, il
che porta i suoi valori appena sopra.</figcaption>
</figure>

??? info "Sorgenti delle misure"

    Le figure sono copiate dagli asset di valutazione della tesi. Il throughput
    usa le misure Kulisch in
    `experiments/02-experiment-numbergroup-single/results/evaluation-cycle-exact.csv`.
    Le figure di risposta e latenza usano le misure sul percorso in ordine
    d'arrivo sotto `build/experiments/fp32-arrival-online/`; le sorgenti della
    latenza sono registrate nell'asset della tesi
    `final_contribution_latency_8rank_sources.json`.
    Le velocità del profilo U280 provengono dalla regressione del commit
    `812a183`, suite `rtl-u280-profile` e `rtl-result-wide-target`; valori e
    script dei grafici sono in `experiments/05-experiment-u280-release/`.
    Le misure sulla scheda, con le catture e gli script che le hanno prese e
    disegnate, sono in `experiments/06-experiment-u280-board/`.

L'ingresso a velocità di linea sulla scheda e le collettive più lunghe o
multi-switch richiedono [ulteriori misure](../5-future-works/hardware.md).
