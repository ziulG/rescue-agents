"""Classe base abstrata para todos os agentes da simulação."""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum, auto
from typing import TYPE_CHECKING

from ..environment.grid import Position
from ..messaging.message import Message, MessageType
from ..messaging.message_bus import MessageBus

if TYPE_CHECKING:
    from ..environment.world import World
    from ..metrics.performance import PerformanceTracker


class AgentStatus(Enum):
    IDLE = auto()
    PATROLLING = auto()
    MOVING = auto()
    EXTINGUISHING = auto()
    CARRYING = auto()
    DELIVERING = auto()
    OFFLINE = auto()


COMMANDER_ID = "BDI-Commander"


class BaseAgent(ABC):
    """Template method dos agentes: perceive → decide → act."""

    def __init__(
        self,
        agent_id: str,
        position: Position,
        bus: MessageBus,
        world: "World",
        metrics: "PerformanceTracker | None" = None,
    ) -> None:
        self.id = agent_id
        self.position = position
        self.bus = bus
        self.world = world
        self.metrics = metrics
        self.status: AgentStatus = AgentStatus.IDLE
        self.bus.register(self.id)
        self._inbox: list[Message] = []

    # Template method
    def step(self) -> None:
        self.perceive()
        self.decide()
        self.act()

    def perceive(self) -> None:
        """Coleta percepções padrão (mensagens do barramento)."""
        self._inbox = self.bus.inbox(self.id)

    @abstractmethod
    def decide(self) -> None:
        """Atualiza o plano interno do agente conforme percepções."""

    @abstractmethod
    def act(self) -> None:
        """Executa a ação resultante do ciclo deliberativo."""

    # Utilidades
    def send(self, receiver: str, type_: MessageType, **payload) -> None:
        self.bus.send(
            Message(
                sender=self.id,
                receiver=receiver,
                type=type_,
                payload=payload,
                tick=self.world.tick,
            )
        )

    def report_status(self, status: AgentStatus, **extra) -> None:
        self.status = status
        self.send(
            COMMANDER_ID,
            MessageType.STATUS_UPDATE,
            status=status.name,
            position=self.position,
            **extra,
        )

    # Movimento na grade
    def move_to(self, position: Position) -> None:
        if self.metrics is not None:
            self.metrics.record_step(self.id)
        self.position = position
