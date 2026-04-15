"""Acompanhamento de métricas para comparação Goal vs Utility (critério do enunciado).

O enunciado pede que comparemos, em tempo real, o desempenho do
Socorrista por Objetivos (FIFO) contra o Socorrista por Utilidade
(sempre a vítima mais próxima). Este módulo mantém os contadores que
alimentam as duas colunas do HUD.

Métricas acompanhadas por agente:
    - `steps`: quantas células o agente andou (1 por movimento).
    - `distance`: soma dos comprimentos de todos os caminhos planejados
      (é um custo acumulado diferente de `steps`: se o socorrista
      planejou um caminho de 10 células, soma 10 aqui, mesmo antes de
      andar).
    - `rescues`: total de vítimas entregues ao hospital.
    - `first_empty_tick`: primeiro tick em que a lista de tarefas do
      agente ficou vazia — mede quem "limpou a fila primeiro".
    - `average_time_per_rescue`: ticks decorridos / resgates realizados.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class AgentMetrics:
    """Pacote de métricas de UM agente individual."""
    steps: int = 0
    distance: int = 0
    rescues: int = 0
    first_empty_tick: int | None = None
    average_time_per_rescue: float | None = None


@dataclass
class PerformanceTracker:
    """Agregador de métricas do jogo inteiro.

    O `defaultdict` garante que, ao perguntar pelas métricas de um
    agente ainda desconhecido, recebemos um `AgentMetrics` zerado em
    vez de erro.
    """
    metrics: dict[str, AgentMetrics] = field(default_factory=lambda: defaultdict(AgentMetrics))
    start_tick: int = 0

    # Registro
    def record_step(self, agent_id: str) -> None:
        """Chamado sempre que o agente pisa em uma nova célula."""
        self.metrics[agent_id].steps += 1

    def record_distance(self, agent_id: str, length: int) -> None:
        """Chamado quando um novo caminho é planejado (soma seu comprimento)."""
        self.metrics[agent_id].distance += length

    def record_rescue(self, agent_id: str) -> None:
        """Chamado quando uma vítima é entregue ao hospital."""
        self.metrics[agent_id].rescues += 1

    def maybe_record_empty(self, agent_id: str, tick: int) -> None:
        """Registra o tick em que a fila do agente esvaziou pela primeira vez.

        "Maybe" porque só preenche se ainda não tiver sido registrado —
        queremos apenas a PRIMEIRA vez que o agente ficou sem tarefas.
        """
        m = self.metrics[agent_id]
        if m.first_empty_tick is None:
            m.first_empty_tick = tick

    # Cálculos derivados
    def update_derived(self, current_tick: int) -> None:
        """Recalcula métricas compostas ao final de cada tick.

        Por enquanto, só o tempo médio por resgate, que depende do
        tick atual. É mais barato recalcular a cada tick do que ficar
        guardando histórico.
        """
        for m in self.metrics.values():
            if m.rescues > 0:
                m.average_time_per_rescue = round(
                    (current_tick - self.start_tick) / m.rescues, 2
                )
            else:
                m.average_time_per_rescue = None

    def for_agent(self, agent_id: str) -> AgentMetrics:
        """Acesso direto às métricas de um agente (usado pelo HUD)."""
        return self.metrics[agent_id]
