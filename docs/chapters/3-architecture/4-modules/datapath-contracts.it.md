---
description: "Contratti di stream, backpressure e ordinamento tra gli stadi del datapath PRISM."
---

# 3.4.1 Contratti del datapath

PRISM ha un'unica ABI di filo e diverse unità di trasferimento interne. Campi
Ethernet e header dei pacchetti sono fissati dal protocollo; beat, tile, intervalli
e stato dell'accumulatore sono contratti di implementazione derivati dal profilo di build.

## Regola di trasferimento

Gli stream tra blocchi usano `valid`/`ready` disaccoppiati. Un trasferimento avviene
solo con `valid && ready`; mentre è fermo, il produttore mantiene stabili payload e
metadati. Lo stato cambia solo dopo che il trasferimento di sua competenza è stato accettato.

Nelle sezioni ampie del percorso RESULT (scheduling dei segmenti, codifica dei tile,
gli alberi di merge, lo slicer, l'arrotondamento finale) gli stadi avanzano a ogni
ciclo e non hanno un ingresso di stallo. Una sezione del genere termina in una coda,
e il suo produttore può inviare un elemento solo se sezione e coda insieme contengono
meno elementi di quanti la coda ne memorizza. Un elemento accettato trova quindi
sempre spazio, e nessun `ready` risale attraverso la sezione. I segnali che
governano un tile intero, come la decisione di prendere il tile successivo, sono
tenuti come una copia registrata ogni 256 bit del tile.

## Confini dei dati

| Confine | Trasporta | Regola di proprietà |
|---|---|---|
| Frame AXI | `tdata`, `tkeep`, `tlast`, `tuser` | Un `tlast` accettato chiude un frame; gli arbitri non intrecciano frame. |
| Frame analizzato | header fisso, numero di byte, identità di ingresso, errori dell'adattatore | Il parsing non implica validità. CONTROL o DATA vedono un frame solo dopo la chiusura e la validazione. |
| Richiesta CONTROL | un comando e un contesto validati | Nessuna tabella cambia prima che la validazione completa di frame e comando sia terminata. |
| Gruppo di issue nativo | fino a 64 INT8, 32 FP16/BF16 o 16 FP32 | Formato, contributore e prima posizione globale viaggiano con i valori. |
| Slice aritmetica | sedici posizioni di elementi | Le slice in parallelo accettano posizioni disgiunte di un unico gruppo di issue nativo. |
| Lane aritmetica | identità dell'operazione e posizione globale dell'elemento | Una posizione possiede lo stato aritmetico fino al completamento: Kulisch per l'accumulo esatto, FP32 per l'accumulo in arrivo. |
| Snapshot del risultato | valori nativi arrotondati e binding dei rank installati | Il mittente del risultato conserva i valori fino alla trasmissione ai destinatari selezionati. |

Il control plane SINGLE gestisce ammissione e ciclo di vita; il ricevitore DATA
gestisce la copertura degli intervalli; le slice esatte o i banchi FP32 online
gestiscono lo stato aritmetico; lo store dei risultati e il mittente possiedono i
valori completati fino alla trasmissione. La temporizzazione dell'uscita non può
cambiare un contributo aritmetico già impegnato.

## Larghezza e identità

| Unità | Larghezza o chiave | Scopo |
|---|---|---|
| Chunk di filo | NumberGroup limitati dall'MTU | Un pacchetto DATA o RESULT; First Element indica la sua posizione globale nel vettore. |
| Beat AXI | `DATA_W`, 512 bit per default | Larghezza fisica dello stream; `tkeep` marca i byte validi. |
| Gruppo di issue nativo | 512 bit nel lettore SINGLE attuale | Fino a quattro slice da sedici lane, indipendenti dai confini dei NumberGroup. |
| Intervallo globale | chiave dell'operazione più primo elemento | Identità dell'accumulatore indipendente dal formato dei pacchetti. |
| Stato dell'accumulatore | FP32 per le policy arrotondate; Kulisch a 320 bit per le policy esatte nel SINGLE attuale | La policy numerica è distinta dai formati dei partial di filo e del RESULT. |

La conversione di formato può cambiare i confini dei gruppi e dei pacchetti; la
posizione globale dell'elemento identifica lo stato dell'accumulatore. Il percorso
SINGLE attivo supporta FP32 in arrivo e Kulisch fisso come policy distinte.

## Invarianti di sicurezza

- Lo storage pieno propaga la backpressure; il lavoro accettato non viene mai perso in silenzio.
- I contributori duplicati non aggiornano un intervallo due volte.
- Gli aggiornamenti FP32 dello stesso elemento globale vengono serializzati tramite
  lettura, addizione e scrittura. Le lane disgiunte di un tile diviso possono
  sovrapporsi; intervalli indipendenti possono entrare a ogni ciclo; l'arbitraggio dei
  banchi definisce l'ordine di ammissione. Una richiesta ferma non può aggiornare lo stato.
- La lunghezza esatta del payload determina `tkeep` e `tlast` in uscita.
- Il reset azzera la proprietà provvisoria e non emette frame parziali.

Queste regole di trasferimento interno restano separate dal layout dei pacchetti sul filo.
