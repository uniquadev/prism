---
description: "prism_single_data_receiver: validazione e ammissione dei frame DATA in PRISM."
---

# `prism_single_data_receiver`

`prism_single_data_receiver` valida un frame DATA completo con NumberGroup prima di
far avanzare la proprietà degli intervalli o di emettere lavoro aritmetico.

## Contratti

- **Stream AXI di ingresso:** accetta frame dei rank con `tkeep` e `tlast` espliciti.
- **Contesto installato:** lega endpoint logici, ID dei contributori, limiti dei
  pacchetti, formati e la generation corrente dell'operazione.
- **Uscita dei tile:** porta valori consecutivi con la loro prima posizione globale;
  i confini dei tile non cambiano l'identità aritmetica.

## Comportamento del contratto

- Controlla i conteggi dei descrittori, la lunghezza del payload, il padding, i
  limiti del frame e il binding, prima che il lettore validato possa emettere i valori.
- Tiene traccia della copertura degli intervalli e di LAST per ciascun
  contributore; gli intervalli sovrapposti non applicano un secondo contributo.
- Ricava la finestra di elementi attiva dall'MTU configurato. Intervalli di elementi
  duplicati o sovrapposti non possono emettere aritmetica due volte. Le
  ritrasmissioni di DATA e il riscontro PROGRESS sono fuori dal contratto SINGLE.

## Moduli e concetti collegati

- [Contratti del datapath](../datapath-contracts.md)
