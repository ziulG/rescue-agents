"""Tipos possíveis de conteúdo de uma célula da grade."""

from __future__ import annotations

from enum import Enum, auto


class CellType(Enum):
    EMPTY = auto()
    FIRE = auto()
    VICTIM = auto()
    HOSPITAL = auto()

    def is_passable(self) -> bool:
        """Define se um agente pode pisar na célula sem efeitos colaterais."""
        # Hospital é alvo de entrega e é livre para passar; fogo bloqueia movimentação.
        return self is not CellType.FIRE
