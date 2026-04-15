
"""Socorrista Sequencial — Agente Baseado em Objetivos.

Amarra a regra FIFO estrita: resgata na ordem exata recebida, mesmo que a
vítima seguinte esteja mais próxima.
"""

from __future__ import annotations

from src.agents.base_agent import COMMANDER_ID
from src.agents.goal_rescuer import GoalRescuer
from src.messaging.message import Message, MessageType


def _make_rescuer(world, bus):
    r = GoalRescuer(agent_id="Rescuer-Goal", position=world.hospital, bus=bus, world=world)
    bus.inbox(COMMANDER_ID)  # limpa status inicial
    return r


def _send_list(bus, rescuer, victims, tick=0):
    bus.send(
        Message(
            sender=COMMANDER_ID,
            receiver=rescuer.id,
            type=MessageType.RESCUE_LIST,
            payload={"victims": list(victims)},
            tick=tick,
        )
    )


def test_fifo_estrito_mesmo_com_vitima_proxima(world_factory, bus, place_victim):
    """Recebe [longe, perto]; deve ir em 'longe' primeiro."""
    world = world_factory()
    rescuer = _make_rescuer(world, bus)
    longe = (0, 0)
    perto = (rescuer.position[0] + 1, rescuer.position[1])
    place_victim(world, longe)
    place_victim(world, perto)

    _send_list(bus, rescuer, [longe, perto])
    rescuer.step()

    assert rescuer.target == longe  # FIFO estrito


def test_entrega_no_hospital_apos_pegar(world_factory, bus, place_victim):
    world = world_factory()
    rescuer = _make_rescuer(world, bus)
    pos_vitima = (rescuer.position[0] + 2, rescuer.position[1])
    place_victim(world, pos_vitima)

    _send_list(bus, rescuer, [pos_vitima])

    for _ in range(40):
        rescuer.step()
        if rescuer.carrying is None and rescuer.target is None and not rescuer.queue:
            break

    assert not world.is_victim(pos_vitima)
    assert rescuer.position == world.hospital


def test_registra_rescue_na_metrica(world_factory, bus, place_victim, simulation):
    # Uso o fixture simulation que já tem metrics ligado.
    world = simulation["world"]
    rescuer = simulation["goal_rescuer"]
    metrics = simulation["metrics"]

    pos_vitima = (rescuer.position[0] + 1, rescuer.position[1])
    place_victim(world, pos_vitima)
    bus = simulation["bus"]
    _send_list(bus, rescuer, [pos_vitima])

    for _ in range(50):
        rescuer.step()
        if metrics.for_agent(rescuer.id).rescues > 0:
            break

    assert metrics.for_agent(rescuer.id).rescues == 1
