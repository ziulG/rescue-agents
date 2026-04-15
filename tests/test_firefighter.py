"""Bombeiro — Agente Reativo Baseado em Modelos.

Amarra as restrições do enunciado:
    - só se move sob ordem do BDI (não procura fogo sozinho);
    - só cruza fronteira de quadrante com `cross_quadrant=True`;
    - apaga fogo e reporta TASK_DONE;
    - ao abandonar missão por fronteira bloqueada, deve informar o BDI.
"""

from __future__ import annotations

import pytest

from src.agents.base_agent import AgentStatus, COMMANDER_ID
from src.agents.firefighter import Firefighter
from src.environment.cell import CellType
from src.messaging.message import Message, MessageType


def _make_firefighter(world, bus, quadrant=1, position=None):
    pos = position if position is not None else world.grid.quadrant_center(quadrant)
    ff = Firefighter(
        agent_id=f"Firefighter-Q{quadrant}",
        home_quadrant=quadrant,
        position=pos,
        bus=bus,
        world=world,
    )
    bus.inbox(COMMANDER_ID)  # limpa status inicial enviado ao comandante
    return ff


def _dispatch(bus, ff, position, cross_quadrant=False, tick=0):
    bus.send(
        Message(
            sender=COMMANDER_ID,
            receiver=ff.id,
            type=MessageType.FIGHT_FIRE,
            payload={"position": position, "cross_quadrant": cross_quadrant},
            tick=tick,
        )
    )


def test_inicia_idle(world_factory, bus):
    world = world_factory()
    ff = _make_firefighter(world, bus)
    assert ff.status is AgentStatus.IDLE


def test_nao_se_move_sem_ordem(world_factory, bus):
    world = world_factory()
    start = world.grid.quadrant_center(1)
    ff = _make_firefighter(world, bus, position=start)

    for _ in range(10):
        ff.step()

    assert ff.position == start


def test_aceita_dispatch_e_planeja_caminho(world_factory, bus, place_fire):
    world = world_factory()
    ff = _make_firefighter(world, bus, position=(1, 1))
    place_fire(world, (3, 1))
    _dispatch(bus, ff, (3, 1), cross_quadrant=False)

    ff.step()

    assert ff.target == (3, 1)
    assert len(ff.path) > 0


def test_apaga_fogo_e_envia_task_done(world_factory, bus, place_fire):
    world = world_factory()
    ff = _make_firefighter(world, bus, position=(2, 1))
    place_fire(world, (3, 1))
    bus.inbox(COMMANDER_ID)
    _dispatch(bus, ff, (3, 1), cross_quadrant=False)

    # Passo 1: aceita dispatch e move-se 1 célula.
    ff.step()
    # Passos subsequentes: chega e apaga.
    for _ in range(6):
        ff.step()
        if ff.target is None:
            break

    assert not world.is_fire((3, 1))
    tipos = [m.type for m in bus.inbox(COMMANDER_ID)]
    assert MessageType.TASK_DONE in tipos


def test_nao_cruza_fronteira_sem_permissao(world_factory, bus, place_fire):
    """Bombeiro de Q1 despachado com cross_quadrant=False não pode pisar em Q2."""
    world = world_factory()
    ff = _make_firefighter(world, bus, position=(9, 5))  # borda direita de Q1
    place_fire(world, (11, 5))  # fogo em Q2
    _dispatch(bus, ff, (11, 5), cross_quadrant=False)

    for _ in range(6):
        ff.step()

    # O bombeiro não deve ter entrado em Q2.
    assert world.grid.quadrant_of(ff.position) == 1


def test_cruza_fronteira_com_permissao(world_factory, bus, place_fire):
    world = world_factory()
    ff = _make_firefighter(world, bus, position=(9, 5))
    place_fire(world, (11, 5))
    _dispatch(bus, ff, (11, 5), cross_quadrant=True)

    for _ in range(10):
        ff.step()
        if ff.target is None:
            break

    assert not world.is_fire((11, 5))


def test_envia_task_abandoned_ao_cruzar_bloqueado(world_factory, bus, place_fire):
    """Regressão do bug: abandono deve ser comunicado ao BDI via TASK_ABANDONED.

    Cenário: alvo está NO mesmo quadrante (cross_quadrant=False), mas há focos
    bloqueando o caminho direto, forçando o BFS a contornar por outro quadrante.
    O bombeiro deve enviar TASK_ABANDONED; hoje ele só reporta IDLE e o fogo
    fica órfão em `assigned_fires` do BDI.
    """
    world = world_factory()
    # Bombeiro em (9, 0) borda direita de Q1, alvo em (0, 9) borda esquerda.
    ff = _make_firefighter(world, bus, quadrant=1, position=(9, 0))
    place_fire(world, (0, 9))
    # Barricada de focos ao longo de y=4 dentro de Q1 forçando BFS contornar por Q2/Q4.
    for x in range(0, 10):
        if (x, 4) != (0, 9) and (x, 4) != ff.position:
            place_fire(world, (x, 4))

    bus.inbox(COMMANDER_ID)
    _dispatch(bus, ff, (0, 9), cross_quadrant=False)

    for _ in range(30):
        ff.step()
        if ff.target is None:
            break

    tipos = [m.type for m in bus.inbox(COMMANDER_ID)]
    # Esta asserção falha antes da correção (MessageType.TASK_ABANDONED não existe).
    assert MessageType.TASK_ABANDONED in tipos, (
        "Bombeiro abandonou missão mas não notificou o BDI — bug de foco órfão."
    )
