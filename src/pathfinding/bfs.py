"""Busca em largura (Aula 06) e utilidades de distância para a grade."""

from __future__ import annotations

from collections import deque
from typing import Callable

from ..environment.grid import Grid, Position


def manhattan(a: Position, b: Position) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


PathNode = tuple[Position, Position | None]


def bfs(
    start: Position,
    goal: Position,
    grid: Grid,
    *,
    is_blocked: Callable[[Position], bool] | None = None,
    allow_goal_block: bool = True,
) -> list[Position]:
    """Retorna o caminho mais curto entre `start` e `goal` usando BFS.

    A grade tem custo uniforme; portanto BFS é completa e ótima (Aula 06).
    Mantemos o conjunto `closed` para evitar reexpansões.
    `allow_goal_block` permite alcançar o destino mesmo se ele for "bloqueado"
    (ex.: célula com fogo é bloqueada para passagem, mas é o alvo do bombeiro).
    """

    if start == goal:
        return [start]

    is_blocked = is_blocked or (lambda pos: not grid.get(pos).is_passable())

    frontier: deque[Position] = deque([start])
    came_from: dict[Position, Position | None] = {start: None}

    while frontier:
        current = frontier.popleft()
        for nb in grid.neighbors_4(current):
            if not grid.in_bounds(nb) or nb in came_from:
                continue
            if nb != goal and is_blocked(nb):
                continue
            if nb == goal and is_blocked(nb) and not allow_goal_block:
                continue
            came_from[nb] = current
            if nb == goal:
                return _reconstruct(came_from, goal)
            frontier.append(nb)

    return []


def _reconstruct(came_from: dict[Position, Position | None], goal: Position) -> list[Position]:
    path: list[Position] = []
    current: Position | None = goal
    while current is not None:
        path.append(current)
        current = came_from[current]
    path.reverse()
    return path
