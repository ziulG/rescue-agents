"""Constantes globais da simulação."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SimulationConfig:
    # Grade
    grid_size: int = 20
    cell_px: int = 30

    # Janela
    hud_width: int = 420
    margin: int = 24
    fps: int = 60

    # Tempo de simulação: ms entre cada tick lógico
    tick_ms: int = 220
    min_tick_ms: int = 60
    max_tick_ms: int = 800
    tick_step_ms: int = 40

    # Eventos estocásticos (probabilidade por tick)
    fire_spawn_prob: float = 0.06
    victim_spawn_prob: float = 0.05
    max_fires: int = 14
    max_victims: int = 18

    # Hospital fica no centro do mapa
    hospital_offset: tuple[int, int] = (0, 0)

    # Quantidade de drones por quadrante (somente reativo simples)
    drones_per_quadrant: int = 1

    # Semente reprodutível (None = aleatório)
    seed: int | None = 7

    # Altura mínima do painel HUD (caso o conteúdo precise de mais espaço que a grade).
    hud_min_height: int = 760

    @property
    def window_size(self) -> tuple[int, int]:
        grid_px = self.grid_size * self.cell_px
        width = grid_px + self.hud_width + self.margin * 3
        height = max(grid_px, self.hud_min_height) + self.margin * 2
        return width, height

    @property
    def hud_height(self) -> int:
        grid_px = self.grid_size * self.cell_px
        return max(grid_px, self.hud_min_height)

    @property
    def grid_origin(self) -> tuple[int, int]:
        return self.margin, self.margin

    @property
    def hud_origin(self) -> tuple[int, int]:
        return self.margin * 2 + self.grid_size * self.cell_px, self.margin

    @property
    def hospital_position(self) -> tuple[int, int]:
        cx = self.grid_size // 2 + self.hospital_offset[0]
        cy = self.grid_size // 2 + self.hospital_offset[1]
        return cx, cy


CONFIG = SimulationConfig()
