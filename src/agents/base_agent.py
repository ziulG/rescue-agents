"""Classe base abstrata para todos os agentes da simulação.

Este arquivo define o "molde" que todos os cinco agentes (drone,
bombeiro, socorristas e BDI) seguem. A ideia central é o padrão de
projeto **Template Method**: a classe base define a ORDEM fixa em que as
etapas de um tick acontecem (perceber → decidir → agir), enquanto cada
subclasse preenche o CONTEÚDO de cada etapa à sua própria maneira.

Analogia: pense num jogador de futebol. Todo jogador, em cada lance,
executa três fases — olhar o campo (perceber), decidir o que fazer
(decidir) e executar o movimento (agir). O que muda do goleiro para o
atacante é o CONTEÚDO dessas fases, mas a ordem é a mesma.

Conceitos que aparecem aqui e são reusados no projeto inteiro:
    - `AgentStatus`: enumeração com os estados possíveis de um agente
      (ocioso, patrulhando, etc.). Usada pelo HUD e pelo BDI.
    - `COMMANDER_ID`: constante com o "endereço postal" do comandante.
      Todos os agentes enviam mensagens para `COMMANDER_ID`.
    - `BaseAgent.send(...)`: atalho para mandar uma mensagem pelo
      `MessageBus`, preenchendo automaticamente remetente e tick.
    - `BaseAgent.move_to(pos)`: move o agente e já registra o passo no
      contador de métricas.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum, auto
from typing import TYPE_CHECKING

from ..environment.grid import Position
from ..messaging.message import Message, MessageType
from ..messaging.message_bus import MessageBus

# `TYPE_CHECKING` é um truque do Python: o bloco abaixo só é lido pelos
# analisadores estáticos (mypy, IDEs). Em tempo de execução ele NÃO roda,
# evitando imports circulares (ex.: World importa agents, agents importa World).
if TYPE_CHECKING:
    from ..environment.world import World
    from ..metrics.performance import PerformanceTracker


class AgentStatus(Enum):
    """Estados possíveis de um agente ao longo da simulação.

    Cada agente assume apenas um subconjunto destes estados:
        - Drone: PATROLLING sempre.
        - Bombeiro: IDLE ↔ MOVING ↔ EXTINGUISHING.
        - Socorristas: IDLE → MOVING → CARRYING → DELIVERING → IDLE.
        - BDI: não entra aqui (não tem posição física).
    """
    IDLE = auto()           # Ocioso, sem tarefa no momento.
    PATROLLING = auto()     # Patrulhando (drones).
    MOVING = auto()         # Deslocando-se para um alvo.
    EXTINGUISHING = auto()  # Chegou ao fogo e está apagando.
    CARRYING = auto()       # Socorrista carregando uma vítima.
    DELIVERING = auto()     # Entregando a vítima no hospital.
    OFFLINE = auto()        # Desligado (reservado para uso futuro).


# Endereço postal do Comandante. Todos os agentes enviam mensagens para
# este id quando precisam reportar algo (fogo visto, status, tarefa
# concluída). Centralizar em uma constante evita "magic strings" e
# facilita renomear no futuro.
COMMANDER_ID = "BDI-Commander"


class BaseAgent(ABC):
    """Template method dos agentes: perceive → decide → act.

    `ABC` (Abstract Base Class) impede que `BaseAgent` seja instanciada
    diretamente — ela só existe para ser herdada. Os métodos `decide`
    e `act` são `@abstractmethod`, então toda subclasse é obrigada a
    fornecê-los.

    Um tick de cada agente SEMPRE segue este roteiro:
        1) perceive(): lê a caixa postal (mensagens pendentes).
        2) decide(): atualiza o plano interno conforme o que percebeu.
        3) act(): executa a ação decidida (mover, apagar fogo, enviar
           mensagens, etc.).
    """

    def __init__(
        self,
        agent_id: str,
        position: Position,
        bus: MessageBus,
        world: "World",
        metrics: "PerformanceTracker | None" = None,
    ) -> None:
        # Identificador único (ex.: "firefighter-q1"). Usado como
        # endereço nas mensagens e como chave nas métricas.
        self.id = agent_id
        # Posição atual (x, y) na grade.
        self.position = position
        # Referência ao barramento central de mensagens.
        self.bus = bus
        # Referência ao mundo — o agente consulta o estado via
        # `self.world.grid`, `self.world.is_fire(...)` etc.
        self.world = world
        # Se não passar tracker, o agente simplesmente não registra
        # métricas (usado no BDI, que não tem posição física).
        self.metrics = metrics
        # Estado inicial: todo agente começa ocioso até receber tarefa.
        self.status: AgentStatus = AgentStatus.IDLE
        # Garante que exista uma caixa postal para este agente no
        # barramento (mesmo que ele nunca envie/receba).
        self.bus.register(self.id)
        # Buffer das mensagens lidas neste tick. É preenchido no
        # `perceive()` e consumido no `decide()`.
        self._inbox: list[Message] = []

    # Template method
    def step(self) -> None:
        """Executa um ciclo completo do agente (chamado a cada tick)."""
        self.perceive()
        self.decide()
        self.act()

    def perceive(self) -> None:
        """Coleta percepções padrão (mensagens do barramento).

        A percepção básica é a leitura da caixa postal. Subclasses
        especializadas (ex.: drone) sobrescrevem para adicionar
        sensoriamento visual da grade ao redor, mas sempre chamando o
        super() para não perder as mensagens.
        """
        self._inbox = self.bus.inbox(self.id)

    @abstractmethod
    def decide(self) -> None:
        """Atualiza o plano interno do agente conforme percepções."""

    @abstractmethod
    def act(self) -> None:
        """Executa a ação resultante do ciclo deliberativo."""

    # Utilidades
    def send(self, receiver: str, type_: MessageType, **payload) -> None:
        """Envia uma mensagem via barramento, preenchendo o envelope.

        `**payload` permite chamar `self.send("bdi", FIRE_REPORT,
        position=(3,5))` que automaticamente vira um dicionário
        `{"position": (3,5)}` no payload.
        """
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
        """Atualiza `self.status` e notifica o BDI.

        O BDI mantém uma tabela de quem está fazendo o quê. Este método
        é o "ponto único de verdade" para mudanças de estado: ele tanto
        altera a flag local quanto envia um STATUS_UPDATE para o
        comandante, garantindo que as duas coisas não saiam de sincronia.
        """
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
        """Move o agente para uma célula vizinha e conta o passo.

        Observação: este método NÃO valida vizinhança — a responsabilidade
        de mover só para células adjacentes é de quem chama (normalmente
        acontece porque o caminho foi planejado pela BFS, que só gera
        passos válidos).
        """
        if self.metrics is not None:
            self.metrics.record_step(self.id)
        self.position = position
