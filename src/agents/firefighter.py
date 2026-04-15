"""Bombeiro — Agente Reativo Baseado em Modelos.

Mantém um modelo interno (quadrante de origem, alvo atual, caminho planejado,
status). Não busca fogo por conta própria — depende do despacho do BDI.
Pode atravessar fronteiras de quadrante quando o BDI emite ordem com a flag
`cross_quadrant=True` (regra de exceção do enunciado).
"""

from __future__ import annotations

from ..environment.grid import Position
from ..messaging.message import Message, MessageType
from ..pathfinding.bfs import bfs
from .base_agent import BaseAgent, AgentStatus, COMMANDER_ID


class Firefighter(BaseAgent):
    def __init__(self, agent_id: str, home_quadrant: int, **kwargs) -> None:
        super().__init__(agent_id, position=kwargs.pop("position"), **kwargs)
        self.home_quadrant = home_quadrant
        self.target: Position | None = None
        self.path: list[Position] = []
        self.cross_quadrant_allowed = False
        self.status = AgentStatus.IDLE
        self.report_status(AgentStatus.IDLE)

    # Ciclo deliberativo
    def decide(self) -> None:
        for message in self._inbox:
            if message.type is MessageType.FIGHT_FIRE:
                self._accept_dispatch(message)

        if self.target is None:
            return

        # Replaneja se o caminho ficou inválido (ex.: novo fogo no caminho).
        if not self.path or self.path[0] != self.position:
            self._plan_path()
            # Sem rota possível (destino cercado ou fora de alcance): libera a missão.
            if not self.path:
                self._abandon_mission(reason="unreachable")

    def act(self) -> None:
        if self.target is None:
            return

        if self.position == self.target:
            extinguished = self.world.remove_fire(self.target)
            self.send(
                COMMANDER_ID,
                MessageType.TASK_DONE,
                kind="fire",
                position=self.target,
                success=extinguished,
            )
            self.target = None
            self.path = []
            self.cross_quadrant_allowed = False
            self.report_status(AgentStatus.IDLE)
            return

        if self.path and len(self.path) > 1:
            next_step = self.path[1]
            # Modelo interno: não cruza quadrante sem permissão expressa.
            if self._would_cross_quadrant(next_step) and not self.cross_quadrant_allowed:
                self._abandon_mission(reason="cross_quadrant_denied")
                return
            self.move_to(next_step)
            self.path.pop(0)
            self.status = AgentStatus.MOVING

    # Helpers
    def _accept_dispatch(self, message: Message) -> None:
        position = tuple(message.payload["position"])  # type: ignore[arg-type]
        self.target = position
        self.cross_quadrant_allowed = bool(message.payload.get("cross_quadrant", False))
        self._plan_path()
        self.status = AgentStatus.MOVING
        self.report_status(AgentStatus.MOVING, target=self.target)

    def _plan_path(self) -> None:
        if self.target is None:
            self.path = []
            return
        # O alvo é uma célula de fogo (bloqueada para passagem) — permitimos chegar nela.
        self.path = bfs(self.position, self.target, self.world.grid, allow_goal_block=True)

    def _would_cross_quadrant(self, position: Position) -> bool:
        return self.world.grid.quadrant_of(position) != self.home_quadrant

    def _abandon_mission(self, *, reason: str) -> None:
        """Sinaliza ao BDI que a missão foi abandonada para que o foco seja reatribuído.

        Sem isto o foco ficaria órfão em `assigned_fires` do Comandante,
        causando acúmulo crônico de incêndios no quadrante.
        """
        if self.target is None:
            return
        self.send(
            COMMANDER_ID,
            MessageType.TASK_ABANDONED,
            kind="fire",
            position=self.target,
            reason=reason,
        )
        self.target = None
        self.path = []
        self.cross_quadrant_allowed = False
        self.report_status(AgentStatus.IDLE)
