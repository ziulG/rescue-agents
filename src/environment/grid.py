"""Estrutura da grade n×n e divisão em quadrantes Q1..Q4."""

from __future__ import annotations

from typing import Iterable, Iterator

from .cell import CellType


Position = tuple[int, int]


class Grid:
    """Grade quadrada com células e suporte a quadrantes.

    Convenção de quadrantes (origem no canto superior-esquerdo):
        Q1 = superior-esquerdo
        Q2 = superior-direito
        Q3 = inferior-esquerdo
        Q4 = inferior-direito
    """

    def __init__(self, size: int) -> None:
        if size < 4 or size % 2 != 0:
            raise ValueError("Tamanho da grade deve ser par e >= 4 para divisão simétrica em quadrantes.")
        self.size = size
        self._cells: list[list[CellType]] = [
            [CellType.EMPTY for _ in range(size)] for _ in range(size)
        ]

    # Acessos básicos
    def in_bounds(self, position: Position) -> bool:
        x, y = position
        return 0 <= x < self.size and 0 <= y < self.size

    def get(self, position: Position) -> CellType:
        x, y = position
        return self._cells[y][x]

    def set(self, position: Position, cell: CellType) -> None:
        x, y = position
        self._cells[y][x] = cell

    # Quadrantes
    def quadrant_of(self, position: Position) -> int:
        x, y = position
        half = self.size // 2
        if x < half and y < half:
            return 1
        if x >= half and y < half:
            return 2
        if x < half and y >= half:
            return 3
        return 4

    def cells_in_quadrant(self, quadrant: int) -> Iterator[Position]:
        half = self.size // 2
        x_range = range(0, half) if quadrant in (1, 3) else range(half, self.size)
        y_range = range(0, half) if quadrant in (1, 2) else range(half, self.size)
        for y in y_range:
            for x in x_range:
                yield x, y

    def quadrant_bounds(self, quadrant: int) -> tuple[int, int, int, int]:
        """Retorna (x_min, y_min, x_max, y_max) inclusivos do quadrante."""
        half = self.size // 2
        x_min = 0 if quadrant in (1, 3) else half
        x_max = (half - 1) if quadrant in (1, 3) else (self.size - 1)
        y_min = 0 if quadrant in (1, 2) else half
        y_max = (half - 1) if quadrant in (1, 2) else (self.size - 1)
        return x_min, y_min, x_max, y_max

    def quadrant_center(self, quadrant: int) -> Position:
        x_min, y_min, x_max, y_max = self.quadrant_bounds(quadrant)
        return (x_min + x_max) // 2, (y_min + y_max) // 2

    # Vizinhança
    @staticmethod
    def neighbors_4(position: Position) -> Iterable[Position]:
        x, y = position
        yield x + 1, y
        yield x - 1, y
        yield x, y + 1
        yield x, y - 1

    def passable_neighbors(self, position: Position) -> Iterator[Position]:
        for nb in self.neighbors_4(position):
            if self.in_bounds(nb) and self.get(nb).is_passable():
                yield nb
