"""Renderiza o mundo (grade, eventos e agentes) na tela do pygame.

O `Renderer` é a camada "visual pura". Ele NÃO altera a lógica do
mundo — só lê `World` + lista de agentes e desenha. Ordem de desenho
em cada frame (`draw`):
    1) `_draw_grid`: fundo, quadrantes com cores sutis, linhas finas
       de grade e linhas grossas nas divisórias Q1/Q2/Q3/Q4.
    2) `_draw_world_events`: hospital, focos de fogo (com pulso) e
       vítimas (coração pulsante).
    3) `_draw_paths`: linhas semitransparentes mostrando o caminho
       planejado de cada agente (camada overlay com alpha).
    4) `_draw_agents`: desenha cada agente na sua célula atual,
       escolhendo o ícone pela classe. Se o socorrista está
       carregando vítima, sobrepõe o `carrying_marker`.

Variáveis visuais principais:
    - `self.config.cell_px`: tamanho de cada célula em pixels.
    - `self.config.grid_origin`: canto superior-esquerdo da grade.
"""

from __future__ import annotations

import math
from typing import Iterable

import pygame

from ..agents.base_agent import BaseAgent
from ..agents.drone import Drone
from ..agents.firefighter import Firefighter
from ..agents.goal_rescuer import GoalRescuer
from ..agents.utility_rescuer import UtilityRescuer
from ..config import SimulationConfig
from ..environment.cell import CellType
from ..environment.world import World
from . import icons
from .theme import THEME


class Renderer:
    def __init__(self, config: SimulationConfig) -> None:
        self.config = config

    # Conversões de coordenadas
    def cell_rect(self, x: int, y: int) -> pygame.Rect:
        ox, oy = self.config.grid_origin
        return pygame.Rect(
            ox + x * self.config.cell_px,
            oy + y * self.config.cell_px,
            self.config.cell_px,
            self.config.cell_px,
        )

    # API principal
    def draw(self, surface: pygame.Surface, world: World, agents: Iterable[BaseAgent]) -> None:
        self._draw_grid(surface, world)
        self._draw_world_events(surface, world)
        self._draw_paths(surface, agents)
        self._draw_agents(surface, agents)

    # Internos
    def _draw_grid(self, surface: pygame.Surface, world: World) -> None:
        size = world.grid.size
        ox, oy = self.config.grid_origin
        full_rect = pygame.Rect(ox, oy, size * self.config.cell_px, size * self.config.cell_px)
        pygame.draw.rect(surface, THEME.panel, full_rect.inflate(8, 8), border_radius=10)

        # Tons sutis para cada quadrante.
        quadrant_colors = {
            1: THEME.quadrant_q1,
            2: THEME.quadrant_q2,
            3: THEME.quadrant_q3,
            4: THEME.quadrant_q4,
        }
        for q in range(1, 5):
            x_min, y_min, x_max, y_max = world.grid.quadrant_bounds(q)
            rect = pygame.Rect(
                ox + x_min * self.config.cell_px,
                oy + y_min * self.config.cell_px,
                (x_max - x_min + 1) * self.config.cell_px,
                (y_max - y_min + 1) * self.config.cell_px,
            )
            pygame.draw.rect(surface, quadrant_colors[q], rect)

        # Linhas finas
        for i in range(size + 1):
            x = ox + i * self.config.cell_px
            y = oy + i * self.config.cell_px
            pygame.draw.line(
                surface, THEME.grid_line,
                (x, oy), (x, oy + size * self.config.cell_px),
            )
            pygame.draw.line(
                surface, THEME.grid_line,
                (ox, y), (ox + size * self.config.cell_px, y),
            )

        # Linha grossa nas divisórias dos quadrantes
        mid_x = ox + (size // 2) * self.config.cell_px
        mid_y = oy + (size // 2) * self.config.cell_px
        pygame.draw.line(surface, THEME.border, (mid_x, oy), (mid_x, oy + size * self.config.cell_px), 2)
        pygame.draw.line(surface, THEME.border, (ox, mid_y), (ox + size * self.config.cell_px, mid_y), 2)

        # Etiquetas dos quadrantes
        from .theme import get_font

        font = get_font(12, bold=True)
        for q in range(1, 5):
            x_min, y_min, x_max, y_max = world.grid.quadrant_bounds(q)
            label = font.render(f"Q{q}", True, THEME.text_muted)
            surface.blit(
                label,
                (
                    ox + x_min * self.config.cell_px + 4,
                    oy + y_min * self.config.cell_px + 2,
                ),
            )

    def _draw_world_events(self, surface: pygame.Surface, world: World) -> None:
        pulse = (math.sin(pygame.time.get_ticks() / 220.0) + 1) / 2
        for position, kind in self._iterate_static_cells(world):
            rect = self.cell_rect(*position)
            if kind is CellType.HOSPITAL:
                icons.draw_hospital(surface, rect)
        for position in world.fires:
            icons.draw_fire(surface, self.cell_rect(*position), pulse)
        for position in world.victims:
            icons.draw_victim(surface, self.cell_rect(*position), pulse)

    def _iterate_static_cells(self, world: World):
        # Apenas o hospital é desenhado como célula fixa.
        yield world.hospital, CellType.HOSPITAL

    def _draw_paths(self, surface: pygame.Surface, agents: Iterable[BaseAgent]) -> None:
        for agent in agents:
            path = getattr(agent, "path", None)
            if not path or len(path) < 2:
                continue
            color = self._agent_color(agent)
            faded = (*color, 90)
            overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            for index in range(len(path) - 1):
                a = self.cell_rect(*path[index]).center
                b = self.cell_rect(*path[index + 1]).center
                pygame.draw.line(overlay, faded, a, b, 3)
            surface.blit(overlay, (0, 0))

    def _draw_agents(self, surface: pygame.Surface, agents: Iterable[BaseAgent]) -> None:
        for agent in agents:
            rect = self.cell_rect(*agent.position)
            if isinstance(agent, Drone):
                icons.draw_drone(surface, rect)
            elif isinstance(agent, Firefighter):
                icons.draw_firefighter(surface, rect)
            elif isinstance(agent, GoalRescuer):
                icons.draw_goal_rescuer(surface, rect)
                if agent.carrying is not None:
                    icons.draw_carrying_marker(surface, rect)
            elif isinstance(agent, UtilityRescuer):
                icons.draw_utility_rescuer(surface, rect)
                if agent.carrying is not None:
                    icons.draw_carrying_marker(surface, rect)

    def _agent_color(self, agent: BaseAgent):
        if isinstance(agent, Drone):
            return THEME.drone
        if isinstance(agent, Firefighter):
            return THEME.firefighter
        if isinstance(agent, GoalRescuer):
            return THEME.goal_rescuer
        if isinstance(agent, UtilityRescuer):
            return THEME.utility_rescuer
        return THEME.text_secondary
