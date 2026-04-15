"""Drone — Agente Reativo Simples (Aula 03 §1).

Este é o agente mais "primitivo" do projeto. Seu nome técnico é
**Agente Reativo Simples**: ele funciona como um par "condição → ação".
Olha o que tem ao redor AGORA e age imediatamente, sem nenhum tipo de
memória do que viu antes.

Analogia: pense num termostato. Se a temperatura está alta, ele liga o
ar; se está baixa, ele desliga. Ele não lembra da temperatura de uma
hora atrás, não planeja, não tem objetivos de longo prazo. O drone é
exatamente assim — só que em cima de uma grade 2D.

Restrições do enunciado (pedidas pelo professor):
- Reage exclusivamente ao que está no sensor no momento atual.
- Não armazena memória de células visitadas.
- Não toma decisões táticas, não apaga fogo, não resgata vítimas.

Como ele patrulha sem memória?
Usamos uma "regra condição-ação determinística sobre a posição atual":
uma função pura `f(posição_atual, quadrante) → próxima_posição`. Dados
o quadrante e a célula onde estou, a próxima célula é calculada
matematicamente (não olhamos para o passado). O resultado visual é uma
serpentina percorrendo o quadrante — como alguém varrendo um quarto em
zigue-zague.
"""

from __future__ import annotations

from ..environment.cell import CellType
from ..environment.grid import Position
from ..messaging.message import MessageType
from .base_agent import BaseAgent, AgentStatus, COMMANDER_ID


class Drone(BaseAgent):
    """Drone de vigilância; patrulha um quadrante e reporta eventos ao BDI.

    Atributos específicos:
        quadrant: Q1/Q2/Q3/Q4 — o retângulo do mapa que este drone
                  patrulha. Ele NUNCA sai daqui.
        status: sempre PATROLLING; não muda durante a vida útil.
    """

    def __init__(self, agent_id: str, quadrant: int, **kwargs) -> None:
        # `kwargs.pop("position")` retira a posição inicial passada pelo
        # bootstrap e repassa para a classe base. Os demais `**kwargs`
        # (bus, world, metrics) seguem direto para o super().
        super().__init__(agent_id, position=kwargs.pop("position"), **kwargs)
        self.quadrant = quadrant
        self.status = AgentStatus.PATROLLING

    # Percepção / decisão / ação
    def decide(self) -> None:
        """Monta a lista de "avistamentos" do tick atual.

        Estratégia do reativo simples: varre o "cone de visão" (célula
        atual + 4 vizinhas) e, para cada coisa relevante detectada,
        memoriza uma mensagem a ser enviada. Nada é guardado entre ticks.
        """
        # Sem memória; o "decidir" do reativo simples só consulta a percepção atual.
        # `self._reports` vira um atributo novo a cada decide() — garante
        # que cada tick começa do zero, sem resquício de avistamentos
        # anteriores.
        self._reports: list[tuple[MessageType, Position]] = []
        for sensed in self._sensor_cells():
            kind = self.world.grid.get(sensed)
            # Regra 1: se enxergou fogo, agenda um FIRE_REPORT.
            if kind is CellType.FIRE:
                self._reports.append((MessageType.FIRE_REPORT, sensed))
            # Regra 2: se enxergou vítima, agenda um VICTIM_REPORT.
            elif kind is CellType.VICTIM:
                self._reports.append((MessageType.VICTIM_REPORT, sensed))
            # Qualquer outra coisa (EMPTY, HOSPITAL) é ignorada.

    def act(self) -> None:
        """Executa as ações decididas: envia relatórios e anda um passo."""
        # 1) Dispara para o BDI todos os avistamentos detectados.
        for msg_type, position in self._reports:
            self.send(COMMANDER_ID, msg_type, position=position)
        # 2) Calcula a próxima posição da patrulha e se move.
        # Observação: o drone sempre se move, mesmo que tenha visto algo
        # interessante. Afinal, "ver" é papel dele; "agir sobre o fogo"
        # é papel do bombeiro.
        next_position = self._next_patrol_step(self.position)
        self.move_to(next_position)

    # Sensor
    def _sensor_cells(self) -> list[Position]:
        """Retorna a lista de células que o drone "enxerga" neste tick.

        Raio de visão = 1 (vizinhança de 4 + célula atual), totalizando
        até 5 células. Se alguma vizinha cair fora da grade, é excluída.
        """
        cells = [self.position]
        for nb in self.world.grid.neighbors_4(self.position):
            if self.world.grid.in_bounds(nb):
                cells.append(nb)
        return cells

    # Padrão de patrulha (sem memória)
    def _next_patrol_step(self, position: Position) -> Position:
        """Serpentina dentro do quadrante, função pura da posição atual.

        Como funciona a serpentina sem memória:
            - Em linhas de índice PAR (contando a partir do topo do
              quadrante), o drone anda para a direita.
            - Em linhas ÍMPARES, anda para a esquerda.
            - Ao atingir a ponta da linha, desce uma célula e a
              próxima linha já terá paridade inversa, revertendo o
              sentido automaticamente.
            - Quando chega no canto inferior-direito/esquerdo, volta ao
              canto inicial (superior-esquerdo), reiniciando o ciclo.

        Tudo isso depende APENAS de (x, y, quadrante). Se teleportarmos
        o drone para qualquer célula do quadrante, ele continua a
        serpentina consistentemente — prova de que não usa memória.
        """
        x_min, y_min, x_max, y_max = self.world.grid.quadrant_bounds(self.quadrant)
        x, y = position
        # Se sair do quadrante (drone novo), volta para o canto superior-esquerdo dele.
        # Caso extremo: útil quando o drone é criado fora do quadrante
        # ou se algum estado inesperado ocorrer.
        if not (x_min <= x <= x_max and y_min <= y <= y_max):
            return x_min, y_min
        # Linhas pares (relativas ao quadrante) varrem para a direita; ímpares para a esquerda.
        # `local_y` é a linha medida DENTRO do quadrante (0 = topo do quadrante).
        local_y = y - y_min
        going_right = local_y % 2 == 0
        if going_right:
            if x < x_max:
                return x + 1, y
            # Fim da linha: desce um e inverte o sentido implicitamente.
            # Se já está na última linha (y == y_max), reinicia a
            # serpentina voltando para (x_max, y_min).
            return (x_max, y_min) if y == y_max else (x, y + 1)
        else:
            if x > x_min:
                return x - 1, y
            # Mesma lógica do ramo anterior, mas espelhada: se esgotou a
            # coluna esquerda na última linha, reinicia em (x_min, y_min).
            return (x_min, y_min) if y == y_max else (x, y + 1)
