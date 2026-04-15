"""Socorrista Otimizador — Agente Baseado em Utilidade (Aula 03 §4).

O que define um Agente Baseado em Utilidade?
    Ele atribui um "valor numérico" (a utilidade) a cada opção
    disponível e sempre escolhe a opção com MAIOR utilidade. Em vez
    de seguir uma fila (como o Goal Rescuer), ele pondera todas as
    vítimas pendentes a cada decisão e escolhe a melhor AGORA.

Função de utilidade deste agente:
    U(v) = −manhattan(self.position, v)

Por que o sinal negativo? Porque queremos MAXIMIZAR a utilidade, mas a
intuição humana é MINIMIZAR a distância (ir à vítima mais próxima).
Colocando o "−", a vítima mais próxima passa a ter a maior utilidade
(o menos-negativo). `argmax(U(v))` vira equivalente a
`argmin(manhattan(v))`.

Analogia: imagine um entregador de comida com 10 pedidos na bolsa. Em
vez de entregar na ordem em que os pedidos chegaram (FIFO), ele olha
o mapa, calcula qual endereço está mais perto dele agora, entrega
esse primeiro, e repete. Resultado: menos caminhada total para o
mesmo número de entregas. É exatamente o que este agente faz.

Diferença crucial para o Goal Rescuer:
    - Goal: estrutura de dados = `deque` (fila ordenada).
    - Utility: estrutura de dados = `set` (conjunto não-ordenado,
      porque a ordem dentro dele não importa — o argmax escolhe
      dinamicamente).
"""

from __future__ import annotations

from ..environment.grid import Position
from ..messaging.message import MessageType
from ..pathfinding.bfs import bfs, manhattan
from .base_agent import BaseAgent, AgentStatus, COMMANDER_ID


class UtilityRescuer(BaseAgent):
    """Socorrista que sempre atende a vítima mais próxima (maior utilidade).

    Atributos:
        pool: CONJUNTO de vítimas ainda não atendidas. Ordem irrelevante.
        target: célula-alvo atual (vítima ou hospital). None = ocioso.
        carrying: coordenada original da vítima carregada (ou None).
        path: caminho planejado via BFS.
    """

    def __init__(self, agent_id: str, **kwargs) -> None:
        super().__init__(agent_id, position=kwargs.pop("position"), **kwargs)
        # `set` em vez de `deque`: a escolha do próximo alvo não depende
        # da ordem de chegada, então um conjunto é a estrutura certa.
        self.pool: set[Position] = set()
        self.target: Position | None = None
        self.carrying: Position | None = None
        self.path: list[Position] = []
        self.report_status(AgentStatus.IDLE)

    def decide(self) -> None:
        """Atualiza pool, seleciona o melhor alvo e replaneja o caminho."""
        # 1) Absorve novas vítimas enviadas pelo BDI.
        for message in self._inbox:
            if message.type is MessageType.RESCUE_LIST:
                for coord in message.payload.get("victims", []):
                    self.pool.add(tuple(coord))

        # 2) Saneamento: remove do pool qualquer vítima que já não existe
        #    mais no mundo (resgatada por outro meio ou erro de mensagem).
        # Garante que o pool reflete o mundo atual.
        self.pool = {pos for pos in self.pool if self.world.is_victim(pos)}

        # 3) Sem alvo e sem carga, mas com pool não-vazio → escolhe o
        #    MELHOR alvo pela função de utilidade.
        if self.target is None and self.carrying is None and self.pool:
            self._select_best_target()

        # 4) Replaneja se o caminho está defasado.
        if self.target is not None and (not self.path or self.path[0] != self.position):
            self._replan()

    def act(self) -> None:
        """Executa o passo do tick: andar, pegar ou entregar."""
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
        """argmax da utilidade = argmin da distância de Manhattan.

        Como U(v) = −manhattan(self.position, v), maximizar U é o mesmo
        que minimizar manhattan — por isso usamos `min(..., key=...)`.
        """
        # Função de utilidade: minimizar distância de Manhattan a partir da posição atual.
        best = min(self.pool, key=lambda v: manhattan(self.position, v))
        self.target = best
        self._replan()
        self.report_status(AgentStatus.MOVING, target=self.target)

    def _handle_arrival(self) -> None:
        """Quando chega no alvo: pega a vítima ou entrega no hospital."""
        if self.carrying is None:
            # Alvo era uma vítima.
            picked = self.world.pick_up_victim(self.target)  # type: ignore[arg-type]
            if picked:
                self.carrying = self.target
                self.pool.discard(self.target)
                self.target = self.world.hospital
                self._replan()
                self.report_status(AgentStatus.CARRYING, target=self.target)
            else:
                # Vítima sumiu do mundo entre ticks — descarta e recalcula.
                self.pool.discard(self.target)
                self.target = None
                self._replan()
        else:
            # Alvo era o hospital → entrega concluída.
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
            # Diferença sutil x GoalRescuer: aqui o novo alvo é escolhido
            # pelo critério de utilidade (menor Manhattan), não pela fila.
            if self.pool:
                self._select_best_target()
            else:
                self.report_status(AgentStatus.IDLE)
                if self.metrics is not None:
                    self.metrics.maybe_record_empty(self.id, self.world.tick)

    def _replan(self) -> None:
        """Recalcula o caminho até o alvo atual via BFS."""
        if self.target is None:
            self.path = []
            return
        self.path = bfs(self.position, self.target, self.world.grid, allow_goal_block=True)
