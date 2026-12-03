---
description: "Eseguire i test di PRISM, gli esperimenti e la build per la scheda Alveo U280."
---

# 2. Primi passi

PRISM contiene la libreria software di riferimento in `repo/prism-ccl` e
l'ambiente RTL e di verifica in `repo/prism-hdl`. La build del bitstream e
l'esecuzione su una Alveo U280 sono descritte in
[2.3 Alveo U280](u280.md).

## Eseguire un esperimento

Dalla radice del repository:

```bash
make experiments
make experiment EXP=01-experiment-single-reduce ARGS="all --seed 7"
make experiment EXP=01-experiment-single-reduce DOCKER=1 ARGS="collect --collective allreduce"
make experiment EXP=01-experiment-single-reduce ARGS="plot --input build/experiments/01-experiment-single-reduce/RUN"
```

Le esecuzioni locali usano uv per fornire Python e le dipendenze bloccate. Con
`DOCKER=1`, Make avvia direttamente Docker: non servono Python e uv sull'host.
`collect` scrive una nuova esecuzione in `build/experiments/`, che non è
tracciata da git; `plot` legge le misure salvate senza avviare la simulazione.
Lo starter misura il traffico dei pacchetti CCL; `02-experiment-numbergroup-single`
esegue le misure sull'RTL.

Senza Make, usa `uv run --python 3.13 experiments/run/launch.py
run 01-experiment-single-reduce -- all`. La [guida a CCL ed esperimenti](ccl-experiments.md)
spiega la topologia, i vettori, le policy, gli import locali della libreria e il
confine tra dispositivo e build.

## Eseguire i test

Dalla radice del repository, il comando consigliato è:

```bash
make test DOCKER=1
```

Costruisce l'immagine di test ed esegue la suite completa con lo stesso runner
usato in locale. Mentre sviluppi, puoi eseguire una suite più piccola:

```bash
make test SUITE=rtl-integration DOCKER=1
```

Usa `make env DOCKER=1` per stampare l'ambiente e `make build DOCKER=1` per
verificare l'elaborazione RTL senza eseguire i test. Rimuovi `DOCKER=1` solo se
Python, Verilator, Cocotb e tshark sono installati in locale.

I report XML dei test sono temporanei e vengono cancellati per impostazione
predefinita. Per conservare i report compatibili con JUnit in
`build/cache/rtl-simulation/results/`, usa:

```bash
make test XML=1 DOCKER=1
```

## Windows senza Make

Bastano Docker Desktop e PowerShell. Questo comando costruisce l'immagine ed
esegue la suite completa in un container, che viene rimosso al termine:

```powershell
docker build --target test -t prism-hdl:dev -f repo/prism-hdl/Dockerfile .; if ($LASTEXITCODE -eq 0) { docker run --rm --mount "type=bind,source=$($PWD.Path),target=/work" --workdir /work --env PRISM_BUILD_DIR=/tmp/prism-build --env COVERAGE_FILE=/tmp/.coverage prism-hdl:dev }
```

Le catture osservate sul DUT vengono scritte in
`repo/prism-hdl/verification/traces/<nome-del-test>/`.

## Da dove iniziare a leggere

- RTL: `repo/prism-hdl/rtl.f` indica l'ordine di compilazione; segui
  `src/core/prism_collective_core.sv` attraverso la pipeline.
- Protocollo e CCL: leggi [CCL ed esperimenti](ccl-experiments.md), poi
  `repo/prism-ccl/src/prism_ccl/domain/`, `wire/` e `application/` per i modelli
  numerici, l'ABI di wire e l'esecuzione dei pacchetti.
- Verifica: `repo/prism-hdl/verification/suites/` compone le suite a partire dai
  test in `verification/tests/`.
