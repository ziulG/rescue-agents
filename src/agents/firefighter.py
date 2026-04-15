"""Bombeiro — Agente Reativo Baseado em Modelos (Aula 03 §2).

Diferença-chave entre "Reativo Simples" e "Reativo Baseado em Modelos":
    - O Reativo Simples (drone) só olha o agora.
    - O Reativo Baseado em Modelos (bombeiro) mantém um pequeno MODELO
      DO MUNDO dentro da cabeça — sabe qual é seu quadrante de origem,
      qual alvo foi ordenado, qual caminho ele planejou, se tem ou não
      permissão de cruzar quadrante.

Analogia: o bombeiro é como um motorista de entrega que recebe o
endereço pelo rádio, abre o GPS (planeja o caminho), guarda na cabeça
o plano e vai executando passo a passo, adaptando se a rota mudar.

Restrições do enunciado:
    1) O bombeiro NÃO SAI do quadrante por conta própria. Só cruza a
       fronteira se o BDI enviar FIGHT_FIRE com `cross_quadrant=True`.
    2) Ele NÃO caça fogo espontaneamente. Sua autonomia é limitada:
       espera ordem do BDI (mensagem FIGHT_FIRE) com a coordenada.

Máquina de estados do bombeiro:

    [IDLE] --recebe FIGHT_FIRE--> [MOVING] --chega no alvo--> apaga fogo
      ^                              |
      |                              +--rota inviável--> abandona e volta a [IDLE]
      |
      +------- após apagar o fogo (envia TASK_DONE) --------+
"""

from __future__ import annotations

from ..environment.grid import Position
from ..messaging.message import Message, MessageType
from ..pathfinding.bfs import bfs
from .base_agent import BaseAgent, AgentStatus, COMMANDER_ID


class Firefighter(BaseAgent):
    """Bombeiro que combate fogo a partir de despachos do BDI.

    Atributos (modelo interno):
        home_quadrant: quadrante natural deste bombeiro (1, 2, 3 ou 4).
                       Ele só "sai de casa" com autorização expressa.
        target: coordenada do foco que está combatendo agora, ou None.
        path: sequência de células planejada pela BFS (inclui a célula
              atual na posição 0). Se vazio, não há plano.
        cross_quadrant_allowed: permissão concedida pelo BDI para sair
              do quadrante durante a missão atual. Reseta ao terminar.
    """

    def __init__(self, agent_id: str, home_quadrant: int, **kwargs) -> None:
        super().__init__(agent_id, position=kwargs.pop("position"), **kwargs)
        self.home_quadrant = home_quadrant
        self.target: Position | None = None
        self.path: list[Position] = []
        self.cross_quadrant_allowed = False
        self.status = AgentStatus.IDLE
        # Reporta imediatamente ao BDI que está ocioso e disponível.
        self.report_status(AgentStatus.IDLE)

    # Ciclo deliberativo
    def decide(self) -> None:
        """Processa despachos e verifica a validade do plano atual."""
        # 1) Aceita qualquer FIGHT_FIRE que tenha chegado. Se vierem vários
        #    na mesma caixa postal, o último sobrescreve — mas o BDI
        #    garante no máximo um despacho por bombeiro por vez.
        for message in self._inbox:
            if message.type is MessageType.FIGHT_FIRE:
                self._accept_dispatch(message)

        # 2) Sem alvo → nada a decidir.
        if self.target is None:
            return

        # Replaneja se o caminho ficou inválido (ex.: novo fogo no caminho).
        # A primeira posição do path DEVE ser a célula atual; se não for,
        # houve alguma inconsistência (ex.: agente se moveu por outro meio)
        # e melhor recalcular do zero.
        if not self.path or self.path[0] != self.position:
            self._plan_path()
            # Sem rota possível (destino cercado ou fora de alcance): libera a missão.
            # Soltar a missão é importante — caso contrário o BDI continua
            # contabilizando este foco como "atribuído" e nunca reencaminha.
            if not self.path:
                self._abandon_mission(reason="unreachable")

    def act(self) -> None:
        """Executa um passo do plano: apaga o fogo ou anda uma célula."""
        # Sem alvo: nada a fazer (o report_status já aconteceu antes).
        if self.target is None:
            return

        # Caso A: já chegamos no alvo → extingue o fogo.
        if self.position == self.target:
            extinguished = self.world.remove_fire(self.target)
            # Notifica o BDI que a tarefa foi concluída. O BDI usa essa
            # mensagem para limpar a intenção e marcar o bombeiro como
            # disponível de novo.
            self.send(
                COMMANDER_ID,
                MessageType.TASK_DONE,
                kind="fire",
                position=self.target,
                success=extinguished,
            )
            # Zera o modelo interno para aceitar a próxima ordem.
            self.target = None
            self.path = []
            self.cross_quadrant_allowed = False
            self.report_status(AgentStatus.IDLE)
            return

        # Caso B: ainda não chegamos → dá um passo no caminho planejado.
        if self.path and len(self.path) > 1:
            # `path[0]` é a célula atual; `path[1]` é o próximo passo.
            next_step = self.path[1]
            # Modelo interno: não cruza quadrante sem permissão expressa.
            # Se a BFS nos deu um caminho que atravessa fronteira mas o BDI
            # não autorizou, abandonamos. Isso é a regra de "cross_quadrant"
            # do enunciado.
            if self._would_cross_quadrant(next_step) and not self.cross_quadrant_allowed:
                self._abandon_mission(reason="cross_quadrant_denied")
                return
            self.move_to(next_step)
            # `pop(0)` remove a célula que acabamos de deixar; agora
            # `path[0]` volta a ser a posição atual.
            self.path.pop(0)
            self.status = AgentStatus.MOVING

    # Helpers
    def _accept_dispatch(self, message: Message) -> None:
        """Aceita um despacho FIGHT_FIRE do BDI.

        Extrai a coordenada do foco e a flag `cross_quadrant`, planeja
        a rota com BFS e passa para o estado MOVING.
        """
        position = tuple(message.payload["position"])  # type: ignore[arg-type]
        self.target = position
        self.cross_quadrant_allowed = bool(message.payload.get("cross_quadrant", False))
        self._plan_path()
        self.status = AgentStatus.MOVING
        self.report_status(AgentStatus.MOVING, target=self.target)

    def _plan_path(self) -> None:
        """Calcula o caminho mais curto até o alvo usando BFS.

        Observe o `allow_goal_block=True`: o destino é uma célula de
        fogo, que é intransitável no geral. Sem esse flag a BFS
        retornaria vazio.
        """
        if self.target is None:
            self.path = []
            return
        # O alvo é uma célula de fogo (bloqueada para passagem) — permitimos chegar nela.
        self.path = bfs(self.position, self.target, self.world.grid, allow_goal_block=True)

    def _would_cross_quadrant(self, position: Position) -> bool:
        """True se a célula pertence a um quadrante diferente do `home`."""
        return self.world.grid.quadrant_of(position) != self.home_quadrant

    def _abandon_mission(self, *, reason: str) -> None:
        """Sinaliza ao BDI que a missão foi abandonada para que o foco seja reatribuído.

        Sem isto o foco ficaria órfão em `assigned_fires` do Comandante,
        causando acúmulo crônico de incêndios no quadrante.

        Dois motivos típicos de abandono:
            - "unreachable": a BFS retornou vazio (sem caminho possível).
            - "cross_quadrant_denied": a única rota viável cruzaria a
              fronteira mas o BDI não autorizou. O BDI, ao receber esta
              mensagem, marca o foco como abandonado e no próximo despacho
              autoriza o desvio com `cross_quadrant=True`.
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
