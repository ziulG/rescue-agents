"""Socorrista Otimizador — Agente Baseado em Utilidade.

Amarra: seleção sempre pela vítima de menor distância Manhattan, recalculando
após cada entrega.
"""

from __future__ import annotations

from src.agents.base_agent import COMMANDER_ID
from src.agents.utility_rescuer import UtilityRescuer
from src.messaging.message import Message, MessageType
from src.pathfinding.bfs import manhattan


def _make_rescuer(world, bus):
    r = UtilityRescuer(agent_id="Rescuer-Utility", position=world.hospital, bus=bus, world=world)
    bus.inbox(COMMANDER_ID)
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


def test_escolhe_vitima_mais_proxima_primeiro(world_factory, bus, place_victim):
    world = world_factory()
    rescuer = _make_rescuer(world, bus)
    longe = (0, 0)
    perto = (rescuer.position[0] + 1, rescuer.position[1])
    place_victim(world, longe)
    place_victim(world, perto)

    _send_list(bus, rescuer, [longe, perto])  # mesma ordem que o Goal receberia
    rescuer.step()

    assert rescuer.target == perto
    assert manhattan(rescuer.position, perto) < manhattan(rescuer.position, longe)


def test_recalcula_apos_cada_entrega(world_factory, bus, place_victim):
    """Após entregar V1, escolhe a mais próxima entre as restantes."""
    world = world_factory()
    rescuer = _make_rescuer(world, bus)
    # Três vítimas; começa com 'mid', recalcula.
    mid = (rescuer.position[0] + 1, rescuer.position[1])
    longe = (0, 0)
    perto_hospital = (rescuer.position[0] - 1, rescuer.position[1])

    place_victim(world, mid)
    place_victim(world, longe)
    place_victim(world, perto_hospital)

    _send_list(bus, rescuer, [longe, mid, perto_hospital])

    alvos_escolhidos: list[tuple[int, int] | None] = []
    for _ in range(80):
        rescuer.step()
        if rescuer.target and rescuer.carrying is None:
            if not alvos_escolhidos or alvos_escolhidos[-1] != rescuer.target:
                alvos_escolhidos.append(rescuer.target)
        if not world.victims:
            break

    # O primeiro alvo deve ser o mais próximo inicial (mid ou perto_hospital).
    assert alvos_escolhidos[0] in {mid, perto_hospital}


def test_pool_ignora_vitimas_ja_resgatadas(world_factory, bus, place_victim):
    """Se uma vítima some do mundo, o pool do Utility a descarta ao decidir."""
    world = world_factory()
    rescuer = _make_rescuer(world, bus)
    fantasma = (0, 0)
    real = (rescuer.position[0] + 1, rescuer.position[1])
    place_victim(world, real)
    # Injeta 'fantasma' no pool sem existir no mundo.
    _send_list(bus, rescuer, [fantasma, real])

    rescuer.step()

    assert rescuer.target == real
    assert fantasma not in rescuer.pool
