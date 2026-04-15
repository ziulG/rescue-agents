"""Socorrista Sequencial — Agente Baseado em Objetivos (Aula 03 §3).

O que define um Agente Baseado em Objetivos?
    Ele tem um GOAL explícito ("esvaziar a fila de vítimas") e persegue
    esse objetivo passo a passo. Diferente do agente reativo, ele faz
    um plano (a rota BFS) para chegar lá.

Política de escolha deste agente:
    FIFO estrito (First-In, First-Out): processa as vítimas EXATAMENTE
    na ordem em que chegaram, mesmo que haja outra vítima pertinho
    esperando. Essa rigidez é intencional — o enunciado pede para
    comparar esta abordagem com o Socorrista por Utilidade, que é
    otimizador.

Analogia: imagine um garçom que atende os clientes estritamente na
ordem em que chegaram ao restaurante, mesmo que o cliente #2 esteja
ao lado do balcão e o cliente #1 esteja na mesa mais distante.
Simples, justo, mas nem sempre eficiente.

Ciclo de vida de um resgate:
    1) Recebe RESCUE_LIST do BDI → enfileira vítimas novas.
    2) Escolhe a primeira da fila como alvo, planeja com BFS.
    3) Anda até a vítima → pick_up_victim() no World.
    4) Replaneja com destino = hospital.
    5) Entrega no hospital → record_rescue → volta ao passo 2 se ainda
       há vítimas na fila; caso contrário, IDLE.
"""

from __future__ import annotations

from collections import deque

from ..environment.grid import Position
from ..messaging.message import MessageType
from ..pathfinding.bfs import bfs
from .base_agent import BaseAgent, AgentStatus, COMMANDER_ID


class GoalRescuer(BaseAgent):
    """Socorrista que atende vítimas em ordem FIFO estrita.

    Atributos:
        queue: fila de vítimas AINDA não atendidas (FIFO).
        target: célula-alvo atual (vítima ou hospital). None = ocioso.
        carrying: se não-None, guarda a coordenada da vítima sendo
                  levada. Usado para saber que o agente está no modo
                  "voltando ao hospital" em vez de "indo até a vítima".
        path: caminho planejado pela BFS.
    """

    def __init__(self, agent_id: str, **kwargs) -> None:
        super().__init__(agent_id, position=kwargs.pop("position"), **kwargs)
        # `deque` é usada como fila com append() ao final e popleft()
        # no início — operações O(1) em ambos os extremos.
        self.queue: deque[Position] = deque()
        self.target: Position | None = None
        self.carrying: Position | None = None  # coordenada original da vítima carregada
        self.path: list[Position] = []
        self.report_status(AgentStatus.IDLE)

    def decide(self) -> None:
        """Processa novas listas de resgate, escolhe alvo e replaneja rota."""
        # 1) Incorpora novas vítimas enviadas pelo BDI.
        for message in self._inbox:
            if message.type is MessageType.RESCUE_LIST:
                for coord in message.payload.get("victims", []):
                    coord_tuple = tuple(coord)
                    # Evita duplicar caso a mesma vítima apareça duas
                    # vezes em listas sucessivas (defensivo).
                    if coord_tuple not in self.queue:
                        self.queue.append(coord_tuple)

        # 2) Se não temos alvo, não estamos carregando ninguém, e a fila
        #    tem gente — então trava a próxima vítima como alvo.
        if self.target is None and self.carrying is None and self.queue:
            self._lock_next_target()

        # 3) Se o caminho está vazio ou desatualizado (não começa na
        #    nossa célula atual), replaneja. Isso acontece quando o mundo
        #    muda (ex.: apareceu um novo fogo no caminho).
        if self.target is not None and (not self.path or self.path[0] != self.position):
            self._replan()

    def act(self) -> None:
        """Executa o passo: andar, pegar vítima ou entregar."""
        # Sem alvo nem vítima nas mãos → ocioso.
        if self.target is None and self.carrying is None:
            self.report_status(AgentStatus.IDLE)
            return

        # Chegou ao alvo: pode ser a vítima OU o hospital.
        if self.position == self.target:
            self._handle_arrival()
            return

        # Caminho com mais de 1 passo → avança uma célula.
        if self.path and len(self.path) > 1:
            next_step = self.path[1]
            self.move_to(next_step)
            self.path.pop(0)
            # Cada passo conta 1 unidade de distância acumulada.
            if self.metrics is not None:
                self.metrics.record_distance(self.id, 1)

    # Helpers
    def _lock_next_target(self) -> None:
        """Escolhe a PRIMEIRA vítima da fila (FIFO estrito) e planeja."""
        # FIFO estrito: pega a primeira da fila, mesmo que distante.
        # A fila só é drenada quando a vítima é pega (em _handle_arrival).
        self.target = self.queue[0]
        self._replan()
        self.report_status(AgentStatus.MOVING, target=self.target)

    def _handle_arrival(self) -> None:
        """Trata o caso "cheguei na célula-alvo" (vítima ou hospital)."""
        if self.carrying is None:
            # Não estou carregando ninguém → o alvo é uma vítima.
            picked = self.world.pick_up_victim(self.target)  # type: ignore[arg-type]
            if picked:
                # Conseguiu pegar: assume modo "carregando" e redireciona
                # o alvo para o hospital.
                self.carrying = self.target
                if self.queue and self.queue[0] == self.target:
                    self.queue.popleft()
                self.target = self.world.hospital
                self._replan()
                self.report_status(AgentStatus.CARRYING, target=self.target)
            else:
                # Vítima já não está lá (foi resgatada por outro evento) — descarta.
                # Isto pode ocorrer se o mundo for modificado entre ticks
                # ou se dois socorristas recebem o mesmo alvo por erro.
                if self.queue and self.queue[0] == self.target:
                    self.queue.popleft()
                self.target = None
                self._replan()
        else:
            # Estava carregando: cheguei no hospital → entrega concluída.
            saved_position = self.carrying
            self.carrying = None
            self.target = None
            self.path = []
            if self.metrics is not None:
                self.metrics.record_rescue(self.id)
            # Informa o BDI para ele liberar a intenção de resgate.
            self.send(
                COMMANDER_ID,
                MessageType.TASK_DONE,
                kind="rescue",
                position=saved_position,
            )
            # Se ainda há fila, pega a próxima vítima imediatamente —
            # sem passar por IDLE.
            if self.queue:
                self._lock_next_target()
            else:
                self.report_status(AgentStatus.IDLE)
                # Marca o tick em que esvaziou (métrica "esvaziou em").
                if self.metrics is not None:
                    self.metrics.maybe_record_empty(self.id, self.world.tick)

    def _replan(self) -> None:
        """Recalcula o caminho atual via BFS."""
        if self.target is None:
            self.path = []
            return
        # `allow_goal_block=True` porque a célula-alvo é a VÍTIMA, que
        # vive em célula marcada como VICTIM (tecnicamente passável, mas
        # a flag não atrapalha; é usado também quando o alvo é o hospital).
        self.path = bfs(self.position, self.target, self.world.grid, allow_goal_block=True)
