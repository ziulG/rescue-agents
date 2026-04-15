"""Canal pub/sub usado para trocar mensagens entre agentes (Aula 04)."""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Iterable

from .message import Message


BROADCAST = "*"


class MessageBus:
    """Caixa postal por agente; entrega imediata, leitura no próximo tick."""

    def __init__(self) -> None:
        self._inboxes: dict[str, deque[Message]] = defaultdict(deque)
        self._history: list[Message] = []

    def register(self, agent_id: str) -> None:
        # Garante que o agente possua uma caixa postal.
        _ = self._inboxes[agent_id]

    def send(self, message: Message) -> None:
        if message.receiver == BROADCAST:
            for agent_id, inbox in self._inboxes.items():
                if agent_id != message.sender:
                    inbox.append(message)
        else:
            self._inboxes[message.receiver].append(message)
        self._history.append(message)

    def inbox(self, agent_id: str) -> list[Message]:
        """Consome todas as mensagens pendentes do agente."""
        inbox = self._inboxes[agent_id]
        messages = list(inbox)
        inbox.clear()
        return messages

    def history(self, limit: int | None = None) -> Iterable[Message]:
        if limit is None:
            return tuple(self._history)
        return tuple(self._history[-limit:])
