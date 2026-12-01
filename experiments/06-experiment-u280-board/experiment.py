"""U280 board experiment entry point.

``collect --backend sim`` runs the reductions on the simulated board top,
``collect --backend board`` on a real card, and ``plot`` compares two runs.
Implementations live in ``src/u280_board``.
"""

from src.u280_board.experiment_tools import collect, main

__all__ = ("collect", "main")


if __name__ == "__main__":
    main()
