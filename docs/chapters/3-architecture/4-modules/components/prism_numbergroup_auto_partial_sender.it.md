---
description: "prism_numbergroup_auto_partial_sender: codifica AUTO senza perdita di somme parziali esatte in PRISM."
---

# `prism_numbergroup_auto_partial_sender`

`prism_numbergroup_auto_partial_sender` esporta come DATA tile parziali esatti o
FP32 già arrotondati. È verificato in un banco RTL dedicato; SINGLE non collega
switch in un albero di riduzione.

## Contratti

- **Ingresso:** tile esatti o FP32 ordinati, con le prime posizioni globali. La
  configurazione di throughput usa per default 128 lane; banchi diagnostici separati
  ne provano 16 e 64.
- **Uscita:** frame DATA limitati dall'MTU, contenenti NumberGroup consecutivi e
  omogenei. Ogni valore usa un formato concreto selezionato senza arrotondamento.

## Percorso dei dati

Classificatori in parallelo scelgono per ogni valore INT8, FP16, BF16, FP32 o
Kulisch. L'ingresso FP32 viene classificato dopo il suo arrotondamento aritmetico:
AUTO non recupera mai la precisione persa da quella policy.
Quando il costo di descrittori e padding è più basso, valori FP32 adiacenti
rappresentabili vengono inviati come un unico gruppo FP32. Gruppi adiacenti uguali
si uniscono anche tra i confini dei tile all'interno di un pacchetto, a meno che il
gruppo precedente termini con padding.
Uno scheduler di segmenti divide ogni tile in segmenti di valori interi che entrano
nell'MTU negoziato. I valori Kulisch viaggiano sulle sedici lane basse di un
segmento, quindi un segmento termina anche prima del primo valore Kulisch che si
trova a sedici o più lane dal suo inizio; le lane oltre la sedicesima sono
native. Un tile di valori stretti con pochi valori Kulisch occupa al massimo quattro
segmenti. Uno store a due banchi scrive e trasmette beat AXI da 512 bit sotto
backpressure.
Se un valore Kulisch esatto non entra nella larghezza di filo configurata per
l'operazione, il mittente termina il frame già presente sull'AXI ed emette un frame
DATA terminale con `ACCUMULATION_INEXACT`. Non tronca mai quel valore.

Misurato in simulazione RTL a 250 MHz su 4096 elementi:

- la configurazione a 128 lane mantiene l'intera finestra, dal primo ingresso
  all'ultima uscita, sopra 100 Gbit/s per ogni formato nativo uniforme;
- il banco diagnostico a 16 lane raggiunge 107,79 Gbit/s di payload in FP32 ed è
  limitato a 32 e 64 Gbit/s con ingresso INT8 e FP16/BF16;
- alimentato da un produttore a otto stripe di banchi esatti, il mittente emette
  126,33 Gbit/s di frame AXI per valori FP32 e Kulisch alternati, e più di
  100 Gbit/s di payload per INT8, FP16, BF16, FP32 e Kulisch uniformi.

Questi sono tassi di interfaccia in simulazione, non un risultato integrato
multi-switch.

## Moduli e concetti collegati

- [Suddivisione in chunk del protocollo](../../1.protocol.md#modello-di-chunking)
- [Contratti del datapath](../datapath-contracts.md)
