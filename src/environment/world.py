"""Estado completo do mundo: grade + eventos dinâmicos."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from ..config import SimulationConfig
from .cell import CellType
from .grid import Grid, Position


@dataclass
class World:
    config: SimulationConfig
    grid: Grid = field(init=False)
    fires: dict[Position, int] = field(default_factory=dict)
    victims: dict[Position, int] = field(default_factory=dict)
    hospital: Position = field(init=False)
    tick: int = 0
    _rng: random.Random = field(init=False)

    def __post_init__(self) -> None:
        self.grid = Grid(self.config.grid_size)
        self.hospital = self.config.hospital_position
        self.grid.set(self.hospital, CellType.HOSPITAL)
        self._rng = random.Random(self.config.seed)

    # Conveniência
    @property
    def total_pending(self) -> int:
        return len(self.fires) + len(self.victims)

    def is_fire(self, position: Position) -> bool:
        return position in self.fires

    def is_victim(self, position: Position) -> bool:
        return position in self.victims

    def is_hospital(self, position: Position) -> bool:
        return position == self.hospital

    # Atualização estocástica
    def update(self) -> None:
        """Avança um tick e gera eventos aleatórios respeitando os limites."""
        self.tick += 1
        if len(self.fires) < self.config.max_fires and self._rng.random() < self.config.fire_spawn_prob:
            self._spawn_event(CellType.FIRE)
        if len(self.victims) < self.config.max_victims and self._rng.random() < self.config.victim_spawn_prob:
            self._spawn_event(CellType.VICTIM)

    def _spawn_event(self, kind: CellType) -> None:
        for _ in range(20):  # tentativas até achar célula livre
            x = self._rng.randrange(self.grid.size)
            y = self._rng.randrange(self.grid.size)
            position = (x, y)
            if self.grid.get(position) is not CellType.EMPTY:
                continue
            self.grid.set(position, kind)
            if kind is CellType.FIRE:
                self.fires[position] = self.tick
            elif kind is CellType.VICTIM:
                self.victims[position] = self.tick
            return

    # Mutadores chamados pelos agentes
    def remove_fire(self, position: Position) -> bool:
        if position in self.fires:
            del self.fires[position]
            self.grid.set(position, CellType.EMPTY)
            return True
        return False

    def pick_up_victim(self, position: Position) -> bool:
        if position in self.victims:
            del self.victims[position]
            self.grid.set(position, CellType.EMPTY)
            return True
        return False
