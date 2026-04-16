"""Painel lateral (HUD) com status do BDI, agentes e métricas comparativas.

Organização do HUD (de cima para baixo), cada um desenhado por um
method privado `_draw_*`:
    1) Header: título, tick atual, TPS (ticks por segundo), estado
       (pausado/rodando) e linha de controles.
    2) BDI: snapshot numérico (nº de crenças, intenções, bombeiros
       ocupados) + frase dos desejos fixos.
    3) Agentes: lista vertical com id, cor e status de cada agente
       físico. Usa `_status_color` para tingir o texto de status.
    4) Métricas • Objetivo vs Utilidade: duas colunas lado a lado
       mostrando, em tempo real, quem está à frente na comparação
       exigida pelo enunciado.
    5) Legenda: guia rápido de cor ↔ tipo de elemento.

`HudContext` é apenas um contêiner de dados que o `main.py` monta a
cada frame e passa para `Hud.draw` — evita assinaturas longas com
vários parâmetros posicionais.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import pygame

from ..agents.base_agent import BaseAgent, AgentStatus
from ..agents.bdi_commander import BDICommander
from ..agents.drone import Drone
from ..agents.firefighter import Firefighter
from ..agents.goal_rescuer import GoalRescuer
from ..agents.utility_rescuer import UtilityRescuer
from ..config import SimulationConfig
from ..environment.world import World
from ..metrics.performance import PerformanceTracker
from .theme import THEME, get_font


@dataclass
class HudContext:
    world: World
    bdi: BDICommander
    agents: list[BaseAgent]
    metrics: PerformanceTracker
    tick_ms: int
    paused: bool


class Hud:
    def __init__(self, config: SimulationConfig) -> None:
        self.config = config

    # API pública
    def draw(self, surface: pygame.Surface, ctx: HudContext) -> None:
        ox, oy = self.config.hud_origin
        width = self.config.hud_width
        height = self.config.hud_height
        panel_rect = pygame.Rect(ox, oy, width, height)

        pygame.draw.rect(surface, THEME.panel, panel_rect, border_radius=12)
        pygame.draw.rect(surface, THEME.border, panel_rect, width=1, border_radius=12)

        cursor_y = oy + 18
        cursor_y = self._draw_header(surface, ox, cursor_y, width, ctx)
        cursor_y = self._draw_bdi_panel(surface, ox, cursor_y, width, ctx)
        cursor_y = self._draw_agents_panel(surface, ox, cursor_y, width, ctx)
        cursor_y = self._draw_metrics_panel(surface, ox, cursor_y, width, ctx)
        self._draw_legend(surface, ox, cursor_y, width)

    # Seções
    def _draw_header(self, surface, ox, cy, width, ctx: HudContext) -> int:
        title = get_font(20, bold=True).render("Smart City • Emergency Ops", True, THEME.text_primary)
        surface.blit(title, (ox + 16, cy))

        tick_label = get_font(12).render(
            f"Tick {ctx.world.tick}   •   {1000 // max(ctx.tick_ms, 1)} tps   •   {'PAUSADO' if ctx.paused else 'RODANDO'}",
            True, THEME.text_secondary,
        )
        surface.blit(tick_label, (ox + 16, cy + 26))

        controls = "Espaço pausa   ↑/↓ velocidade   R reinicia   Esc sai"
        controls_label = get_font(11).render(controls, True, THEME.text_muted)
        surface.blit(controls_label, (ox + 16, cy + 46))

        pygame.draw.line(surface, THEME.border, (ox + 16, cy + 70), (ox + width - 16, cy + 70))
        return cy + 82

    def _draw_bdi_panel(self, surface, ox, cy, width, ctx: HudContext) -> int:
        header = get_font(13, bold=True).render("BDI • Comandante", True, THEME.bdi)
        surface.blit(header, (ox + 16, cy))
        cy += 20

        snapshot = ctx.bdi.snapshot()
        items = [
            ("Crenças (fogos)", str(snapshot["fires_known"])),
            ("Crenças (vítimas)", str(snapshot["victims_known"])),
            ("Intenções: despachos de fogo", str(snapshot["fire_intentions"])),
            ("Intenções: resgates atribuídos", str(snapshot["rescue_intentions"])),
            ("Bombeiros ocupados", ", ".join(snapshot["busy_firefighters"]) or "—"),  # type: ignore[arg-type]
        ]
        for label, value in items:
            label_surf = get_font(12).render(label, True, THEME.text_secondary)
            value_surf = get_font(12, bold=True).render(value, True, THEME.text_primary)
            surface.blit(label_surf, (ox + 18, cy))
            surface.blit(value_surf, (ox + width - 18 - value_surf.get_width(), cy))
            cy += 18

        desires = "Desejos: extinguir todos os fogos • resgatar todas as vítimas"
        desires_surf = get_font(11).render(desires, True, THEME.text_muted)
        surface.blit(desires_surf, (ox + 18, cy))
        cy += 20
        pygame.draw.line(surface, THEME.border, (ox + 16, cy), (ox + width - 16, cy))
        return cy + 10

    def _draw_agents_panel(self, surface, ox, cy, width, ctx: HudContext) -> int:
        header = get_font(13, bold=True).render("Agentes", True, THEME.text_primary)
        surface.blit(header, (ox + 16, cy))
        cy += 20

        for agent in ctx.agents:
            color = self._color_for(agent)
            pygame.draw.circle(surface, color, (ox + 22, cy + 8), 5)
            label = get_font(12).render(agent.id, True, THEME.text_primary)
            surface.blit(label, (ox + 34, cy))

            status_color = self._status_color(agent.status)
            status_text = agent.status.name.capitalize()
            status_surf = get_font(11).render(status_text, True, status_color)
            surface.blit(status_surf, (ox + width - 18 - status_surf.get_width(), cy + 1))
            cy += 18

        cy += 4
        pygame.draw.line(surface, THEME.border, (ox + 16, cy), (ox + width - 16, cy))
        return cy + 10

    def _draw_metrics_panel(self, surface, ox, cy, width, ctx: HudContext) -> int:
        header = get_font(13, bold=True).render(
            "Métricas • Objetivo vs Utilidade", True, THEME.text_primary,
        )
        surface.blit(header, (ox + 16, cy))
        cy += 24

        goal_id = ctx.bdi.goal_rescuer_id
        utility_id = ctx.bdi.utility_rescuer_id
        goal_metrics = ctx.metrics.for_agent(goal_id)
        utility_metrics = ctx.metrics.for_agent(utility_id)

        col_width = (width - 48) // 2
        col_x_goal = ox + 16
        col_x_utility = ox + 32 + col_width

        self._draw_metric_column(surface, col_x_goal, cy, col_width, "Objetivo (FIFO)", THEME.goal_rescuer, goal_metrics)
        self._draw_metric_column(surface, col_x_utility, cy, col_width, "Utilidade (ótima)", THEME.utility_rescuer, utility_metrics)

        cy += 150
        pygame.draw.line(surface, THEME.border, (ox + 16, cy), (ox + width - 16, cy))
        return cy + 10

    def _draw_metric_column(self, surface, x, y, width, title, color, metrics) -> None:
        pygame.draw.rect(surface, THEME.panel_alt, (x, y, width, 140), border_radius=8)
        pygame.draw.rect(surface, color, (x, y, width, 3), border_radius=8)

        pad = 10
        title_surf = get_font(12, bold=True).render(title, True, color)
        surface.blit(title_surf, (x + pad, y + 8))

        lines = [
            ("Vítimas resgatadas", str(metrics.rescues)),
            ("Passos na grade", str(metrics.steps)),
            ("Distância total", str(metrics.distance)),
            ("Esvaziou em", str(metrics.first_empty_tick) if metrics.first_empty_tick is not None else "—"),
            ("Tempo/resgate", f"{metrics.average_time_per_rescue:.1f}" if metrics.average_time_per_rescue else "—"),
        ]
        line_y = y + 30
        for label, value in lines:
            label_surf = get_font(11).render(label, True, THEME.text_secondary)
            value_surf = get_font(11, bold=True).render(value, True, THEME.text_primary)
            surface.blit(label_surf, (x + pad, line_y))
            surface.blit(value_surf, (x + width - pad - value_surf.get_width(), line_y))
            line_y += 20

    def _draw_legend(self, surface, ox, cy, width) -> None:
        header = get_font(12, bold=True).render("Legenda", True, THEME.text_primary)
        surface.blit(header, (ox + 16, cy))
        cy += 18

        rows = [
            ("Drone (Reativo Simples)", THEME.drone),
            ("Bombeiro (Reativo c/ Modelo)", THEME.firefighter),
            ("Socorrista por Objetivos", THEME.goal_rescuer),
            ("Socorrista por Utilidade", THEME.utility_rescuer),
            ("Fogo", THEME.fire_core),
            ("Vítima", THEME.victim),
            ("Hospital", THEME.hospital),
        ]
        for label, color in rows:
            pygame.draw.circle(surface, color, (ox + 22, cy + 7), 5)
            text = get_font(11).render(label, True, THEME.text_secondary)
            surface.blit(text, (ox + 34, cy))
            cy += 16

    # Helpers
    def _color_for(self, agent: BaseAgent):
        if isinstance(agent, Drone):
            return THEME.drone
        if isinstance(agent, Firefighter):
            return THEME.firefighter
        if isinstance(agent, GoalRescuer):
            return THEME.goal_rescuer
        if isinstance(agent, UtilityRescuer):
            return THEME.utility_rescuer
        return THEME.text_secondary

    def _status_color(self, status: AgentStatus):
        mapping = {
            AgentStatus.IDLE: THEME.status_idle,
            AgentStatus.PATROLLING: THEME.drone,
            AgentStatus.MOVING: THEME.status_busy,
            AgentStatus.EXTINGUISHING: THEME.status_alert,
            AgentStatus.CARRYING: THEME.status_busy,
            AgentStatus.DELIVERING: THEME.status_busy,
            AgentStatus.OFFLINE: THEME.text_muted,
        }
        return mapping.get(status, THEME.text_primary)
