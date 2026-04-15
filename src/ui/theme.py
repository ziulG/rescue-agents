"""Paleta de cores e tipografia da interface.

Arquivo de "identidade visual" da simulação. Centraliza:
    - Todas as cores (fundo, texto, agentes, eventos, status).
    - Função `hex_to_rgb` para converter `#RRGGBB` em tupla RGB.
    - Cache de fontes do sistema (`get_font`), evitando recriar a fonte
      a cada frame.

Significado semântico das cores-chave:
    fire_core / fire_glow  → laranja/amarelo (fogo, com pulsação).
    victim                 → rosa (coração da vítima).
    hospital               → verde médico.
    drone                  → ciano (patrulha aérea).
    firefighter            → vermelho (escudo bombeiro).
    goal_rescuer           → roxo (diamante FIFO).
    utility_rescuer        → dourado (estrela ótima).
    bdi                    → azul (comandante).
"""

from __future__ import annotations

from dataclasses import dataclass

import pygame


Color = tuple[int, int, int]


def hex_to_rgb(value: str) -> Color:
    """Converte cor hexadecimal (#RRGGBB) em tupla RGB."""
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


@dataclass(frozen=True)
class Theme:
    # Plano de fundo geral
    background: Color = hex_to_rgb("#0B1220")
    panel: Color = hex_to_rgb("#111A2C")
    panel_alt: Color = hex_to_rgb("#172238")
    border: Color = hex_to_rgb("#1E2C46")

    # Texto
    text_primary: Color = hex_to_rgb("#E5ECF6")
    text_secondary: Color = hex_to_rgb("#8FA0BD")
    text_muted: Color = hex_to_rgb("#5C6B85")

    # Grade
    grid_line: Color = hex_to_rgb("#1A2740")
    quadrant_q1: Color = hex_to_rgb("#101A2C")
    quadrant_q2: Color = hex_to_rgb("#0E1B2D")
    quadrant_q3: Color = hex_to_rgb("#0F1B30")
    quadrant_q4: Color = hex_to_rgb("#101D33")

    # Eventos do mundo
    fire_core: Color = hex_to_rgb("#F97316")
    fire_glow: Color = hex_to_rgb("#FBBF24")
    victim: Color = hex_to_rgb("#F472B6")
    hospital: Color = hex_to_rgb("#34D399")

    # Agentes
    drone: Color = hex_to_rgb("#22D3EE")
    firefighter: Color = hex_to_rgb("#EF4444")
    goal_rescuer: Color = hex_to_rgb("#A78BFA")
    utility_rescuer: Color = hex_to_rgb("#FBBF24")
    bdi: Color = hex_to_rgb("#60A5FA")

    # Status
    status_idle: Color = hex_to_rgb("#64748B")
    status_busy: Color = hex_to_rgb("#FACC15")
    status_done: Color = hex_to_rgb("#34D399")
    status_alert: Color = hex_to_rgb("#F87171")

    # Caminhos
    path_overlay: Color = hex_to_rgb("#3B82F6")


THEME = Theme()


_FONT_CACHE: dict[tuple[str, int, bool], pygame.font.Font] = {}


def get_font(size: int = 14, bold: bool = False, family: str | None = None) -> pygame.font.Font:
    """Cria/recupera uma fonte do sistema com cache."""
    family = family or _default_family()
    key = (family, size, bold)
    cached = _FONT_CACHE.get(key)
    if cached is not None:
        return cached
    font = pygame.font.SysFont(family, size, bold=bold)
    _FONT_CACHE[key] = font
    return font


def _default_family() -> str:
    """Tenta usar uma fonte limpa quando disponível no sistema."""
    candidates = [
        "Inter",
        "SF Pro Text",
        "SF Pro Display",
        "Helvetica Neue",
        "Helvetica",
        "Arial",
    ]
    available = pygame.font.get_fonts()
    normalized = {name.replace(" ", "").lower() for name in available}
    for candidate in candidates:
        if candidate.replace(" ", "").lower() in normalized:
            return candidate
    return pygame.font.get_default_font()
