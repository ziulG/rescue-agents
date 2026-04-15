"""Entry point da simulação — Sistema de Gestão de Emergências em uma Smart City.

Execução:
    python main.py
"""

from __future__ import annotations

import sys

import pygame

from src.bootstrap import advance_tick, initialize_state
from src.config import CONFIG
from src.ui.hud import Hud, HudContext
from src.ui.renderer import Renderer
from src.ui.theme import THEME


def run() -> None:
    pygame.init()
    pygame.display.set_caption("Smart City • Emergency Ops")
    config = CONFIG
    surface = pygame.display.set_mode(config.window_size)
    clock = pygame.time.Clock()

    renderer = Renderer(config)
    hud = Hud(config)

    state = initialize_state(config)

    tick_accumulator = 0
    tick_ms = config.tick_ms
    paused = False

    while True:
        dt = clock.tick(config.fps)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    pygame.quit()
                    return
                if event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_UP:
                    tick_ms = max(config.min_tick_ms, tick_ms - config.tick_step_ms)
                elif event.key == pygame.K_DOWN:
                    tick_ms = min(config.max_tick_ms, tick_ms + config.tick_step_ms)
                elif event.key == pygame.K_r:
                    state = initialize_state(config)
                    tick_accumulator = 0

        if not paused:
            tick_accumulator += dt
            while tick_accumulator >= tick_ms:
                tick_accumulator -= tick_ms
                advance_tick(state)

        _render(surface, renderer, hud, state, tick_ms, paused)
        pygame.display.flip()


def _render(surface, renderer: Renderer, hud: Hud, state, tick_ms: int, paused: bool) -> None:
    surface.fill(THEME.background)
    renderer.draw(surface, state["world"], state["agents"])
    hud.draw(
        surface,
        HudContext(
            world=state["world"],
            bdi=state["bdi"],
            agents=state["agents"],
            metrics=state["metrics"],
            tick_ms=tick_ms,
            paused=paused,
        ),
    )


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit(0)
