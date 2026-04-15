"""Definição das mensagens trocadas entre agentes.

Neste projeto os agentes NÃO conversam diretamente: eles enviam e
recebem mensagens através de um canal central (o `MessageBus`). Este
módulo define o "formato envelope" dessas mensagens e o "cardápio" de
tipos permitidos.

Analogia: se o `MessageBus` é um correio interno, este arquivo é o
modelo de formulário de carta e a lista de assuntos padronizados.

Tipos de mensagem — por quem envia e por que:
    - FIRE_REPORT / VICTIM_REPORT: enviadas pelos DRONES ao BDI. É a
      "vista aérea" que alimenta o comandante com o que foi visto no
      mapa.
    - FIGHT_FIRE: enviada pelo BDI aos BOMBEIROS; carrega a coordenada
      do foco e um `cross_quadrant` indicando se o bombeiro tem
      permissão para sair do próprio quadrante.
    - RESCUE_LIST: enviada pelo BDI aos SOCORRISTAS (Objetivos ou
      Utilidade), contendo a lista de vítimas a atender.
    - STATUS_UPDATE: qualquer agente → BDI, informando mudança de
      estado interno (ex.: bombeiro passou de IDLE para MOVING).
    - TASK_DONE: confirma que a tarefa recebida foi concluída. O BDI
      usa para liberar a intenção correspondente.
    - TASK_ABANDONED: a tarefa foi descartada por algum motivo
      (ex.: o fogo já havia sido apagado por outro caminho).
"""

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
    """Envelope imutável de uma mensagem.

    Campos:
        sender: id do agente que enviou (ex.: "drone-q1", "bdi").
        receiver: id do destinatário. Use "*" para broadcast.
        type: um dos `MessageType` acima.
        payload: dicionário livre com os dados específicos do tipo
                 (ex.: {"position": (3, 5), "cross_quadrant": False}).
        tick: tick da simulação em que a mensagem foi criada — útil
              para depuração e para o histórico no HUD.

    `frozen=True` impede que a mensagem seja alterada depois de criada,
    garantindo que um agente não consiga modificar algo já enviado.
    """

    sender: str
    receiver: str
    type: MessageType
    payload: dict[str, Any] = field(default_factory=dict)
    tick: int = 0
