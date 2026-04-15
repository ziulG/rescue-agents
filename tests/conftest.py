"""Fixtures compartilhadas para a suite de testes.

Toda a simulação é instanciada em modo headless: não chamamos `pygame.init()`
nem `pygame.display.set_mode()`. `src.bootstrap` foi pensado exatamente para
permitir isso — ele só compõe objetos de domínio.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Callable

import pytest

from src.bootstrap import build_simulation, initialize_state
from src.config import SimulationConfig
from src.environment.cell import CellType
from src.environment.world import World
from src.messaging.message_bus import MessageBus


@pytest.fixture
def config_factory() -> Callable[..., SimulationConfig]:
    """Produz um SimulationConfig com overrides opcionais.

    O tamanho padrão é mantido em 20 para casar com a apresentação, mas os
    testes podem reduzir para acelerar cenários determinísticos.
    """

    def _make(**overrides) -> SimulationConfig:
        base = SimulationConfig()
        return replace(base, **overrides)

    return _make


@pytest.fixture
def world_factory(config_factory) -> Callable[..., World]:
    """Mundo isolado com seed controlada e sem agentes."""

    def _make(seed: int = 7, size: int = 20, **cfg_overrides) -> World:
        cfg = config_factory(seed=seed, grid_size=size, **cfg_overrides)
        return World(config=cfg)

    return _make


@pytest.fixture
def bus() -> MessageBus:
    return MessageBus()


@pytest.fixture
def simulation(config_factory):
    """Sistema completo instanciado, pronto para rodar ticks."""
    cfg = config_factory()
    return initialize_state(cfg)


@pytest.fixture
def build_simulation_with(config_factory):
    """Permite instanciar a simulação com overrides pontuais do SimulationConfig."""

    def _make(**overrides):
        cfg = config_factory(**overrides)
        return initialize_state(cfg)

    return _make


@pytest.fixture
def place_fire():
    """Helper: injeta um foco em uma posição específica do mundo (bypassa RNG)."""

    def _apply(world: World, position) -> None:
        world.grid.set(position, CellType.FIRE)
        world.fires[position] = world.tick

    return _apply


@pytest.fixture
def place_victim():
    """Helper: injeta uma vítima em uma posição específica do mundo."""

    def _apply(world: World, position) -> None:
        world.grid.set(position, CellType.VICTIM)
        world.victims[position] = world.tick

    return _apply
