"""Socorrista Sequencial — Agente Baseado em Objetivos.

O objetivo é deixar a fila de resgates vazia. Processa as vítimas exatamente
na ordem recebida (FIFO), independentemente de proximidade.
"""

from __future__ import annotations

from collections import deque

from ..environment.grid import Position
from ..messaging.message import MessageType
from ..pathfinding.bfs import bfs
from .base_agent import BaseAgent, AgentStatus, COMMANDER_ID


class GoalRescuer(BaseAgent):
    def __init__(self, agent_id: str, **kwargs) -> None:
        super().__init__(agent_id, position=kwargs.pop("position"), **kwargs)
        self.queue: deque[Position] = deque()
        self.target: Position | None = None
        self.carrying: Position | None = None  # coordenada original da vítima carregada
        self.path: list[Position] = []
        self.report_status(AgentStatus.IDLE)

    def decide(self) -> None:
        for message in self._inbox:
            if message.type is MessageType.RESCUE_LIST:
                for coord in message.payload.get("victims", []):
                    coord_tuple = tuple(coord)
                    if coord_tuple not in self.queue:
                        self.queue.append(coord_tuple)

        if self.target is None and self.carrying is None and self.queue:
            self._lock_next_target()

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
    def _lock_next_target(self) -> None:
        # FIFO estrito: pega a primeira da fila, mesmo que distante.
        self.target = self.queue[0]
        self._replan()
        self.report_status(AgentStatus.MOVING, target=self.target)

    def _handle_arrival(self) -> None:
        if self.carrying is None:
            picked = self.world.pick_up_victim(self.target)  # type: ignore[arg-type]
            if picked:
                self.carrying = self.target
                if self.queue and self.queue[0] == self.target:
                    self.queue.popleft()
                self.target = self.world.hospital
                self._replan()
                self.report_status(AgentStatus.CARRYING, target=self.target)
            else:
                # Vítima já não está lá (foi resgatada por outro evento) — descarta.
                if self.queue and self.queue[0] == self.target:
                    self.queue.popleft()
                self.target = None
                self._replan()
        else:
            # Entregou no hospital.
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
            if self.queue:
                self._lock_next_target()
            else:
                self.report_status(AgentStatus.IDLE)
                if self.metrics is not None:
                    self.metrics.maybe_record_empty(self.id, self.world.tick)

    def _replan(self) -> None:
        if self.target is None:
            self.path = []
            return
        self.path = bfs(self.position, self.target, self.world.grid, allow_goal_block=True)
