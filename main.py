"""Entry point da simulação — Sistema de Gestão de Emergências em uma Smart City.

Execução:
    python main.py

Este arquivo é o "motor de apresentação": abre a janela do pygame, lê
teclas, chama `advance_tick` nos momentos certos e redesenha a tela. A
inteligência dos agentes NÃO vive aqui — aqui só está o laço que mantém
o programa vivo e responsivo.

Fluxo em um parágrafo:
    1) Inicializa pygame, cria renderizador, HUD e estado do mundo.
    2) Em loop: lê eventos (teclado/fechar janela), acumula tempo e,
       quando passa um intervalo `tick_ms`, executa `advance_tick` —
       podendo rodar mais de um tick por frame se a simulação está
       acelerada.
    3) Redesenha a cada frame (~60fps), independente de quantos ticks
       aconteceram.

Controles (também documentados no README):
    Espaço  → pausa / retoma
    ↑       → acelera (tick_ms menor)
    ↓       → desacelera (tick_ms maior)
    R       → reinicia do zero
    Esc / Q → sai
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
    """Loop principal: inicializa pygame e mantém a simulação rodando."""
    pygame.init()
    pygame.display.set_caption("Smart City • Emergency Ops")
    config = CONFIG
    surface = pygame.display.set_mode(config.window_size)
    # `Clock` controla o FPS — `clock.tick(fps)` dorme o tanto necessário
    # para manter a taxa de quadros estável.
    clock = pygame.time.Clock()

    renderer = Renderer(config)
    hud = Hud(config)

    # `state` é o dicionário montado pelo bootstrap; contém mundo,
    # agentes, BDI e métricas. Quando apertamos R, sobrescrevemos este
    # dicionário — assim resetamos tudo de uma vez.
    state = initialize_state(config)

    # Controle de timing: acumulamos milissegundos até completarem um
    # `tick_ms`. Assim o loop visual (60fps) roda mais vezes que o
    # lógico (~4-5tps), criando animação suave.
    tick_accumulator = 0
    tick_ms = config.tick_ms
    paused = False

    while True:
        # dt = ms decorridos desde o último clock.tick() — chave para
        # que a simulação não acelere/desacelere conforme o hardware.
        dt = clock.tick(config.fps)

        # --- Tratamento de eventos (teclado, fechar janela) ---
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
                    # Diminuir tick_ms = menos tempo entre ticks =
                    # simulação mais RÁPIDA. Limitado por min_tick_ms.
                    tick_ms = max(config.min_tick_ms, tick_ms - config.tick_step_ms)
                elif event.key == pygame.K_DOWN:
                    # Aumentar tick_ms = mais tempo entre ticks =
                    # simulação mais LENTA. Limitado por max_tick_ms.
                    tick_ms = min(config.max_tick_ms, tick_ms + config.tick_step_ms)
                elif event.key == pygame.K_r:
                    # Reset total: cria um novo state e zera o acumulador.
                    state = initialize_state(config)
                    tick_accumulator = 0

        # --- Avanço lógico da simulação ---
        if not paused:
            tick_accumulator += dt
            # `while` em vez de `if`: se o usuário acelerou muito ou o
            # frame demorou, processamos múltiplos ticks em sequência
            # para manter a simulação consistente com o tempo real.
            while tick_accumulator >= tick_ms:
                tick_accumulator -= tick_ms
                advance_tick(state)

        # --- Renderização ---
        _render(surface, renderer, hud, state, tick_ms, paused)
        # `flip()` troca o buffer: o frame recém-desenhado aparece na tela.
        pygame.display.flip()


def _render(surface, renderer: Renderer, hud: Hud, state, tick_ms: int, paused: bool) -> None:
    """Desenha um frame completo: fundo, grade + agentes, HUD lateral."""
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
    # Captura Ctrl+C no terminal para encerrar limpo (sem stack trace feio).
    try:
        run()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit(0)
