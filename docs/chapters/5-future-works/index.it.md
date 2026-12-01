---
description: "Prossimi passi per PRISM: test a velocità di linea sulla scheda, riduzioni multi-switch, protocollo e formati numerici."
---

# 5. Sviluppi futuri

La tesi individua le seguenti estensioni del prototipo SINGLE attuale. Le prime
priorità sono i test a velocità di linea sulla scheda e l'integrazione multi-switch; su queste basi
si potranno ampliare collettive e formati numerici e svolgere studi applicativi.

| Area | Ambito |
| --- | --- |
| [Hardware](hardware.md) | Test e misure sulla U280 e datapath multi-switch. |
| [Protocollo](protocol.md) | NumberGroup Kulisch compressi e interoperabilità RoCE. |
| [Formati numerici](numerics.md) | Nuove collettive, operatori, politiche di accumulo e formati a scala condivisa. |
| [Applicazioni](applications.md) | Effetti delle riduzioni esatte sulla convergenza e sul tempo di soluzione in AI e HPC. |

Le pagine distinguono le evidenze già disponibili dalle implementazioni e dalle
misure ancora necessarie. La build per la U280 rispetta i vincoli di timing ed esegue
riduzioni corrette su una scheda reale; restano da misurare l'ingresso a
velocità di linea, la potenza sulla scheda e il funzionamento multi-switch.
