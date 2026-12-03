---
description: "I moduli RTL di PRISM e i contratti tra di essi."
---

# 3.4 Moduli RTL

Questo capitolo parte dai confini di integrazione e arriva ai blocchi che possiedono
stato del nodo collettivo e dei suoi prototipi RTL isolati. Ogni pagina spiega
responsabilità, interfacce, stato e backpressure. Un breve riquadro di intestazione
compare solo quando il modulo ha un initiation interval utile, una pipeline
registrata chiaramente individuabile o una memoria architetturalmente rilevante.

`II` indica l'initiation interval, misurato in cicli di clock senza stalli dovuti alla
backpressure. La profondità della pipeline conta gli stadi registrati nel percorso
interno indicato; non è la latenza end-to-end dei moduli con stato. Memoria indica lo
storage RTL o un'interfaccia di memoria esplicita; l'utilizzo esatto di BRAM, LUTRAM e
URAM dipende dai parametri, dal dispositivo e dai risultati della sintesi.

L'astrazione numerica chiave è l'intervallo globale di elementi. DATA e RESULT possono
usare confini di NumberGroup e di pacchetto diversi, mentre l'accumulo resta
indipendente dalla suddivisione in pacchetti. Leggi il [modello di chunking](../1.protocol.md#modello-di-chunking)
prima di seguire il datapath collettivo.

## 3.4.1 Contratti del datapath

[Contratti del datapath](datapath-contracts.md) definisce le regole di trasferimento,
proprietà, identità e larghezza condivise dai componenti qui sotto.

## 3.4.2 Componenti

Le pagine qui sotto trattano i moduli che possiedono stato o definiscono un'interfaccia;
piccoli convertitori, FIFO, arbitri e i dettagli interni delle tabelle sono lasciati al sorgente.

1. [`prism_u280_top`](components/prism_u280_top.md): colloca il core dietro una porta 100G della Alveo U280.
2. [`prism_collective_core`](components/prism_collective_core.md): compone i percorsi riutilizzabili di controllo e collettivi.
3. [`prism_single_control_plane`](components/prism_single_control_plane.md): valida le richieste in banda e gestisce il ciclo di vita SINGLE.
4. [`prism_single_data_receiver`](components/prism_single_data_receiver.md): valida i DATA NumberGroup prima di emettere lavoro aritmetico.
5. [`prism_single_native_stream_egress`](components/prism_single_native_stream_egress.md): invia i frame RESULT nativi ai binding dei rank installati.
6. [`prism_numbergroup_auto_partial_sender`](components/prism_numbergroup_auto_partial_sender.md): esporta tile parziali esatti come frame DATA limitati, in un banco RTL separato.
