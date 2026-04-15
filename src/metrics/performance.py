"""Acompanhamento de métricas para comparação Goal vs Utility (critério do enunciado)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class AgentMetrics:
    steps: int = 0
    distance: int = 0
    rescues: int = 0
    first_empty_tick: int | None = None
    average_time_per_rescue: float | None = None


@dataclass
class PerformanceTracker:
    metrics: dict[str, AgentMetrics] = field(default_factory=lambda: defaultdict(AgentMetrics))
    start_tick: int = 0

    # Registro
    def record_step(self, agent_id: str) -> None:
        self.metrics[agent_id].steps += 1

    def record_distance(self, agent_id: str, length: int) -> None:
        self.metrics[agent_id].distance += length

    def record_rescue(self, agent_id: str) -> None:
        self.metrics[agent_id].rescues += 1

    def maybe_record_empty(self, agent_id: str, tick: int) -> None:
        m = self.metrics[agent_id]
        if m.first_empty_tick is None:
            m.first_empty_tick = tick

    # Cálculos derivados
    def update_derived(self, current_tick: int) -> None:
        for m in self.metrics.values():
            if m.rescues > 0:
                m.average_time_per_rescue = round(
                    (current_tick - self.start_tick) / m.rescues, 2
                )
            else:
                m.average_time_per_rescue = None

    def for_agent(self, agent_id: str) -> AgentMetrics:
        return self.metrics[agent_id]
