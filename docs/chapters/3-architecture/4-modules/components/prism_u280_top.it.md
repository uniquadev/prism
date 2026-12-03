---
description: "prism_u280_top collega il core PRISM a una porta 100G della Alveo U280 tramite il sottosistema CMAC di OpenNIC."
---

# `prism_u280_top`

`prism_u280_top` inserisce `prism_collective_core` su una Alveo U280 con una
porta 100G e nessuna interfaccia verso l'host. Riutilizza così com'erano due
moduli della shell OpenNIC, il sottosistema CMAC e l'adattatore di pacchetti, e
fornisce ciò che la shell altrimenti riceve dal lato PCIe: clock, reset e le
scritture di registro che abilitano il MAC.

```text
porta QSFP28 0 <-> cmac_subsystem <-> packet_adapter <-> prism_collective_core
                   (clock MAC)        (cambio di clock)   (250 MHz)
```

## Contratti

- **Clock:** `prism_u280_clocks` ricava il clock del core a 250 MHz e il clock dei
  registri a 125 MHz dall'oscillatore della scheda a 100 MHz, con un solo MMCM,
  così i due sono allineati in fase; rilascia il reset di accensione dopo che
  l'MMCM si è agganciato.
- **Avvio del MAC:** `prism_cmac_bringup` resetta il sottosistema CMAC e ne scrive
  i registri nell'ordine del driver OpenNIC: RS-FEC (se la build usa `RS_FEC=1`),
  il ricevitore e, quando il ricevitore segnala l'allineamento, il trasmettitore.
  Continua a interrogare il ricevitore e ricade sulla segnalazione di remote fault
  se l'allineamento si perde.
- **Frame:** l'adattatore scarta i frame non indirizzati alla sua porta e passa al
  core frame completi a 250 MHz; i frame del core escono con la loro lunghezza in
  byte.
- **Indirizzi:** la porta 0 risponde a `LOCAL_MAC_BASE` (`02:50:52:49:53:00`) e
  accetta solo operazioni il cui contesto indica `MANAGER_MAC`
  (`02:50:52:49:53:ff`) come manager.

## Comportamento del contratto

- Il core è costruito con una porta, accumulo Kulisch a 280 bit, al massimo due
  termini originali per elemento e quattro banchi esatti; l'accumulo FP32 in
  arrivo non è incluso.
- Un frame che arriva prima che il link sia attivo viene perso; nel design
  nulla attende il link.
- `hbm_cattrip` è tenuto a zero, come deve fare ogni design per U280.
- Senza `__synthesis__`, il sottosistema CMAC non ha transceiver: i suoi frame
  entrano ed escono da porte di stream nel clock del MAC, che la simulazione della
  scheda pilota.

## Moduli e concetti collegati

- [`prism_collective_core`](prism_collective_core.md)
- [Alveo U280](../../../2-getting-started/u280.md)
