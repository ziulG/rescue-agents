"""Ícones desenhados via pygame.draw — sem dependência de assets externos.

Cada função `draw_*` recebe uma superfície pygame e um retângulo (uma
célula da grade) e desenha um ícone dentro dele usando apenas primitivas
(polígonos, círculos, retângulos). Vantagem: não há imagens .png para
carregar; o código é autocontido e escala suavemente.

Ícones mantidos aqui (um por bloco, comentário resumido no topo):
    draw_fire            → chama pontiaguda com brilho pulsante.
    draw_victim          → coração rosa (equação paramétrica).
    draw_hospital        → quadrado verde com cruz branca.
    draw_drone           → triângulo ciano com halo.
    draw_firefighter     → escudo vermelho com cruz branca.
    draw_goal_rescuer    → diamante roxo (FIFO).
    draw_utility_rescuer → estrela dourada (ótima).
    draw_carrying_marker → bolinha rosa no canto, indica socorrista
                            carregando vítima.

A função interna `_scale_color` clareia/escurece cores multiplicando
cada canal RGB por um fator — usada para criar brilhos/pulsações.
"""

from __future__ import annotations

import math

import pygame

from .theme import THEME, Color


def _scale_color(color: Color, factor: float) -> Color:
    return tuple(max(0, min(255, int(c * factor))) for c in color)  # type: ignore[return-value]


def draw_fire(surface: pygame.Surface, rect: pygame.Rect, pulse: float) -> None:
    """Desenha uma chama pontiaguda para cima, com brilho pulsante."""
    cx, cy = rect.center
    half_w = rect.width // 2 - 3
    half_h = rect.height // 2 - 2
    tip = (cx, cy - half_h - 1 + int(pulse * 2))
    right = (cx + half_w, cy + half_h // 3)
    bottom_r = (cx + half_w // 2, cy + half_h)
    bottom_l = (cx - half_w // 2, cy + half_h)
    left = (cx - half_w, cy + half_h // 3)

    glow = _scale_color(THEME.fire_glow, 0.85 + 0.15 * pulse)
    core = _scale_color(THEME.fire_core, 0.85 + 0.15 * pulse)
    pygame.draw.polygon(surface, glow, [tip, right, bottom_r, bottom_l, left])

    inner_tip = (cx, cy - half_h + 2)
    inner_right = (cx + half_w // 2, cy + half_h // 4)
    inner_bottom = (cx, cy + half_h // 2)
    inner_left = (cx - half_w // 2, cy + half_h // 4)
    pygame.draw.polygon(surface, core, [inner_tip, inner_right, inner_bottom, inner_left])
    pygame.draw.circle(surface, (255, 244, 210), (cx, cy + half_h // 6), max(1, half_w // 5))


def draw_victim(surface: pygame.Surface, rect: pygame.Rect, pulse: float) -> None:
    """Coração com brilho discreto."""
    cx, cy = rect.center
    size = rect.width // 2 - 3
    color = _scale_color(THEME.victim, 0.85 + 0.15 * pulse)
    points = []
    for i in range(60):
        angle = 2 * math.pi * (i / 60)
        x = 16 * math.sin(angle) ** 3
        y = -(13 * math.cos(angle) - 5 * math.cos(2 * angle) - 2 * math.cos(3 * angle) - math.cos(4 * angle))
        points.append((cx + x * size / 18, cy + y * size / 18))
    pygame.draw.polygon(surface, color, points)


def draw_hospital(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Quadrado verde claro com cruz branca."""
    pad = 3
    body = rect.inflate(-pad * 2, -pad * 2)
    pygame.draw.rect(surface, THEME.hospital, body, border_radius=4)
    cross_color = (245, 250, 252)
    cw = max(2, body.width // 5)
    ch = max(2, body.height // 5)
    pygame.draw.rect(surface, cross_color, (body.centerx - cw // 2, body.top + 4, cw, body.height - 8))
    pygame.draw.rect(surface, cross_color, (body.left + 4, body.centery - ch // 2, body.width - 8, ch))


def draw_drone(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Triângulo apontando para cima envolto em halo."""
    cx, cy = rect.center
    size = rect.width // 2 - 4
    halo_color = _scale_color(THEME.drone, 0.35)
    pygame.draw.circle(surface, halo_color, (cx, cy), size + 4, width=2)
    points = [
        (cx, cy - size),
        (cx + size, cy + size - 1),
        (cx - size, cy + size - 1),
    ]
    pygame.draw.polygon(surface, THEME.drone, points)
    pygame.draw.circle(surface, (10, 30, 50), (cx, cy + size // 4), max(2, size // 4))


def draw_firefighter(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Escudo quadrado com marca de cruz do bombeiro."""
    cx, cy = rect.center
    size = rect.width // 2 - 3
    body_rect = pygame.Rect(cx - size, cy - size, size * 2, size * 2)
    pygame.draw.rect(surface, THEME.firefighter, body_rect, border_radius=4)
    pygame.draw.rect(surface, _scale_color(THEME.firefighter, 0.55), body_rect, width=2, border_radius=4)

    stripe_color = (240, 240, 240)
    cw = max(2, size // 2)
    pygame.draw.rect(surface, stripe_color, (cx - cw // 2, cy - size + 2, cw, size * 2 - 4))
    pygame.draw.rect(surface, stripe_color, (cx - size + 2, cy - cw // 2, size * 2 - 4, cw))


def draw_goal_rescuer(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Diamante roxo (Socorrista por Objetivos — segue lista FIFO)."""
    cx, cy = rect.center
    size = rect.width // 2 - 3
    points = [(cx, cy - size), (cx + size, cy), (cx, cy + size), (cx - size, cy)]
    pygame.draw.polygon(surface, THEME.goal_rescuer, points)
    pygame.draw.polygon(surface, _scale_color(THEME.goal_rescuer, 0.5), points, width=2)


def draw_utility_rescuer(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Estrela dourada (Socorrista por Utilidade — escolhe vítima ótima)."""
    cx, cy = rect.center
    size = rect.width // 2 - 2
    points = []
    for i in range(10):
        angle = -math.pi / 2 + i * math.pi / 5
        radius = size if i % 2 == 0 else size // 2
        points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    pygame.draw.polygon(surface, THEME.utility_rescuer, points)
    pygame.draw.polygon(surface, _scale_color(THEME.utility_rescuer, 0.5), points, width=2)


def draw_carrying_marker(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Pequeno coração indicando que o socorrista está carregando uma vítima."""
    cx, cy = rect.center
    pygame.draw.circle(surface, THEME.victim, (cx + rect.width // 4, cy - rect.height // 4), 3)
