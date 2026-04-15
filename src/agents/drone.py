"""Drone — Agente Reativo Simples (Aula 03 §1).

Restrições do enunciado:
- Reage exclusivamente ao que está no sensor no momento atual.
- Não armazena memória de células visitadas.
- Não toma decisões táticas, não apaga fogo, não resgata vítimas.

A patrulha é uma regra condição-ação determinística sobre a posição atual:
descreve uma serpentina dentro do quadrante do drone — calculada a cada tick
sem consultar histórico. Tecnicamente trata-se de uma função pura
`f(posição_atual, quadrante) → próxima_posição`.
"""

from __future__ import annotations

from ..environment.cell import CellType
from ..environment.grid import Position
from ..messaging.message import MessageType
from .base_agent import BaseAgent, AgentStatus, COMMANDER_ID


class Drone(BaseAgent):
    def __init__(self, agent_id: str, quadrant: int, **kwargs) -> None:
        super().__init__(agent_id, position=kwargs.pop("position"), **kwargs)
        self.quadrant = quadrant
        self.status = AgentStatus.PATROLLING

    # Percepção / decisão / ação
    def decide(self) -> None:
        # Sem memória; o "decidir" do reativo simples só consulta a percepção atual.
        self._reports: list[tuple[MessageType, Position]] = []
        for sensed in self._sensor_cells():
            kind = self.world.grid.get(sensed)
            if kind is CellType.FIRE:
                self._reports.append((MessageType.FIRE_REPORT, sensed))
            elif kind is CellType.VICTIM:
                self._reports.append((MessageType.VICTIM_REPORT, sensed))

    def act(self) -> None:
        for msg_type, position in self._reports:
            self.send(COMMANDER_ID, msg_type, position=position)
        next_position = self._next_patrol_step(self.position)
        self.move_to(next_position)

    # Sensor
    def _sensor_cells(self) -> list[Position]:
        cells = [self.position]
        for nb in self.world.grid.neighbors_4(self.position):
            if self.world.grid.in_bounds(nb):
                cells.append(nb)
        return cells

    # Padrão de patrulha (sem memória)
    def _next_patrol_step(self, position: Position) -> Position:
        """Serpentina dentro do quadrante, função pura da posição atual."""
        x_min, y_min, x_max, y_max = self.world.grid.quadrant_bounds(self.quadrant)
        x, y = position
        # Se sair do quadrante (drone novo), volta para o canto superior-esquerdo dele.
        if not (x_min <= x <= x_max and y_min <= y <= y_max):
            return x_min, y_min
        # Linhas pares (relativas ao quadrante) varrem para a direita; ímpares para a esquerda.
        local_y = y - y_min
        going_right = local_y % 2 == 0
        if going_right:
            if x < x_max:
                return x + 1, y
            # Fim da linha: desce um e inverte o sentido implicitamente.
            return (x_max, y_min) if y == y_max else (x, y + 1)
        else:
            if x > x_min:
                return x - 1, y
            return (x_min, y_min) if y == y_max else (x, y + 1)
