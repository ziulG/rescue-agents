"""Canal pub/sub usado para trocar mensagens entre agentes (Aula 04).

O `MessageBus` é o "correio central" do sistema: cada agente registra
uma caixa postal (`inbox`) nele, envia cartas para outros agentes (ou
broadcast) e, no próximo tick, lê tudo que chegou. Este padrão é a
implementação prática do que a Aula 04 chama de *arquitetura de
comunicação por quadro-negro / pub-sub*.

Por que usar um barramento em vez de chamadas diretas entre agentes?
    - Desacopla os agentes: o drone não precisa saber qual objeto
      concreto é o BDI — só dispara uma `FIRE_REPORT` endereçada a
      `"bdi"`.
    - Facilita o broadcast (ex.: "avisar todos os bombeiros").
    - Permite inspeção posterior: o `_history` guarda todas as
      mensagens, e o HUD usa isso para mostrar o fluxo em tempo real.
"""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Iterable

from .message import Message


# Endereço especial: quando o `receiver` é "*", a mensagem é copiada
# para a inbox de TODOS os agentes, exceto o próprio remetente.
BROADCAST = "*"


class MessageBus:
    """Caixa postal por agente; entrega imediata, leitura no próximo tick.

    Detalhe importante: o envio é síncrono (a mensagem fica disponível
    na caixa postal imediatamente), mas os agentes só costumam LER a
    inbox na sua etapa `perceive()`, que acontece uma vez por tick.
    Isso cria naturalmente um "delay" de 1 tick entre enviar e processar.
    """

    def __init__(self) -> None:
        # `defaultdict(deque)` evita ter que checar "a caixa postal
        # existe?" toda vez — se o agente ainda não tinha inbox, ela é
        # criada vazia automaticamente.
        self._inboxes: dict[str, deque[Message]] = defaultdict(deque)
        # Histórico usado pelo HUD para listar as últimas mensagens.
        self._history: list[Message] = []

    def register(self, agent_id: str) -> None:
        """Garante explicitamente que o agente tenha uma caixa postal.

        Útil chamar no bootstrap para que agentes sem mensagens ainda
        apareçam nas estruturas internas.
        """
        # Garante que o agente possua uma caixa postal.
        _ = self._inboxes[agent_id]

    def send(self, message: Message) -> None:
        """Deposita uma mensagem na caixa postal do destinatário.

        Se o destinatário for `BROADCAST` ("*"), a mensagem é entregue
        a todos os agentes registrados, exceto o próprio remetente.
        """
        if message.receiver == BROADCAST:
            for agent_id, inbox in self._inboxes.items():
                if agent_id != message.sender:
                    inbox.append(message)
        else:
            self._inboxes[message.receiver].append(message)
        # Todas as mensagens são guardadas no histórico,
        # mesmo as de broadcast (uma única entrada).
        self._history.append(message)

    def inbox(self, agent_id: str) -> list[Message]:
        """Consome todas as mensagens pendentes do agente.

        Retorna uma lista com tudo que chegou desde a última leitura e
        **esvazia** a caixa postal. Isso garante que um agente processe
        cada mensagem apenas uma vez.
        """
        inbox = self._inboxes[agent_id]
        messages = list(inbox)
        inbox.clear()
        return messages

    def history(self, limit: int | None = None) -> Iterable[Message]:
        """Retorna o histórico global de mensagens (para o HUD)."""
        if limit is None:
            return tuple(self._history)
        return tuple(self._history[-limit:])
