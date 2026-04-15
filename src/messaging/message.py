"""Definição das mensagens trocadas entre agentes."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any


class MessageType(Enum):
    # Drones → BDI
    FIRE_REPORT = auto()
    VICTIM_REPORT = auto()

    # BDI → Bombeiros
    FIGHT_FIRE = auto()

    # BDI → Socorristas
    RESCUE_LIST = auto()

    # Agentes → BDI
    STATUS_UPDATE = auto()
    TASK_DONE = auto()
    TASK_ABANDONED = auto()


@dataclass(frozen=True)
class Message:
    sender: str
    receiver: str
    type: MessageType
    payload: dict[str, Any] = field(default_factory=dict)
    tick: int = 0
