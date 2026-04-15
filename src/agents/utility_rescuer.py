"""Socorrista Otimizador — Agente Baseado em Utilidade.

Recebe a mesma lista do BDI mas escolhe sempre a vítima mais próxima.
Função de utilidade: U(v) = -manhattan(self.position, v).
Recalcula o argmax após cada salvamento.
"""

from __future__ import annotations

from ..environment.grid import Position
from ..messaging.message import MessageType
from ..pathfinding.bfs import bfs, manhattan
from .base_agent import BaseAgent, AgentStatus, COMMANDER_ID


class UtilityRescuer(BaseAgent):
    def __init__(self, agent_id: str, **kwargs) -> None:
        super().__init__(agent_id, position=kwargs.pop("position"), **kwargs)
        self.pool: set[Position] = set()
        self.target: Position | None = None
        self.carrying: Position | None = None
        self.path: list[Position] = []
        self.report_status(AgentStatus.IDLE)

    def decide(self) -> None:
        for message in self._inbox:
            if message.type is MessageType.RESCUE_LIST:
                for coord in message.payload.get("victims", []):
                    self.pool.add(tuple(coord))

        # Garante que o pool reflete o mundo atual.
        self.pool = {pos for pos in self.pool if self.world.is_victim(pos)}

        if self.target is None and self.carrying is None and self.pool:
            self._select_best_target()

        if self.target is not None and (not self.path or self.path[0] != self.position):
            self._replan()

    def act(self) -> None:
        if self.target is None and self.carrying is None:
            self.report_status(AgentStatus.IDLE)
            return

        if self.position == self.target:
            self._handle_arrival()
            return

        if self.path and len(self.path) > 1:
            next_step = self.path[1]
            self.move_to(next_step)
            self.path.pop(0)
            if self.metrics is not None:
                self.metrics.record_distance(self.id, 1)

    # Helpers
    def _select_best_target(self) -> None:
        # Função de utilidade: minimizar distância de Manhattan a partir da posição atual.
        best = min(self.pool, key=lambda v: manhattan(self.position, v))
        self.target = best
        self._replan()
        self.report_status(AgentStatus.MOVING, target=self.target)

    def _handle_arrival(self) -> None:
        if self.carrying is None:
            picked = self.world.pick_up_victim(self.target)  # type: ignore[arg-type]
            if picked:
                self.carrying = self.target
                self.pool.discard(self.target)
                self.target = self.world.hospital
                self._replan()
                self.report_status(AgentStatus.CARRYING, target=self.target)
            else:
                self.pool.discard(self.target)
                self.target = None
                self._replan()
        else:
            saved_position = self.carrying
            self.carrying = None
            self.target = None
            self.path = []
            if self.metrics is not None:
                self.metrics.record_rescue(self.id)
            self.send(
                COMMANDER_ID,
                MessageType.TASK_DONE,
                kind="rescue",
                position=saved_position,
            )
            if self.pool:
                self._select_best_target()
            else:
                self.report_status(AgentStatus.IDLE)
                if self.metrics is not None:
                    self.metrics.maybe_record_empty(self.id, self.world.tick)

    def _replan(self) -> None:
        if self.target is None:
            self.path = []
            return
        self.path = bfs(self.position, self.target, self.world.grid, allow_goal_block=True)
