"""Drone — Agente Reativo Simples.

Amarra as restrições do enunciado:
    - reage somente ao sensor atual (sem memória);
    - não altera o mundo (não apaga fogo, não resgata vítima);
    - serpentina é função pura da posição + quadrante.
"""

from __future__ import annotations

from src.agents.drone import Drone
from src.environment.cell import CellType
from src.messaging.message import MessageType
from src.messaging.message_bus import MessageBus
from src.agents.base_agent import COMMANDER_ID


def _make_drone(world, bus, quadrant=1, position=None):
    pos = position if position is not None else world.grid.quadrant_bounds(quadrant)[:2]
    return Drone(agent_id=f"Drone-Q{quadrant}", quadrant=quadrant, position=pos, bus=bus, world=world)


def test_detecta_fogo_no_sensor_e_reporta(world_factory, bus, place_fire):
    world = world_factory()
    drone = _make_drone(world, bus, quadrant=1, position=(3, 3))
    place_fire(world, (3, 3))
    bus.register(COMMANDER_ID)

    drone.step()

    msgs = bus.inbox(COMMANDER_ID)
    tipos = [(m.type, m.payload.get("position")) for m in msgs]
    assert (MessageType.FIRE_REPORT, (3, 3)) in tipos


def test_detecta_vitima_vizinha_e_reporta(world_factory, bus, place_victim):
    world = world_factory()
    drone = _make_drone(world, bus, quadrant=1, position=(3, 3))
    place_victim(world, (4, 3))  # vizinho direito
    bus.register(COMMANDER_ID)

    drone.step()

    msgs = bus.inbox(COMMANDER_ID)
    tipos = [(m.type, m.payload.get("position")) for m in msgs]
    assert (MessageType.VICTIM_REPORT, (4, 3)) in tipos


def test_nao_apaga_fogo_nem_resgata(world_factory, bus, place_fire, place_victim):
    world = world_factory()
    drone = _make_drone(world, bus, quadrant=1, position=(3, 3))
    place_fire(world, (3, 3))
    place_victim(world, (4, 3))

    drone.step()

    assert world.is_fire((3, 3))
    assert world.is_victim((4, 3))


def test_nao_tem_memoria_de_celulas_visitadas(world_factory, bus):
    world = world_factory()
    drone = _make_drone(world, bus, quadrant=1, position=(0, 0))

    # Drone não deve expor qualquer estrutura de "histórico de visitas".
    for atributo_proibido in ("visited", "history", "memory", "seen_cells"):
        assert not hasattr(drone, atributo_proibido), (
            f"Drone é reativo simples — não pode ter {atributo_proibido}"
        )


def test_serpentina_e_funcao_pura(world_factory, bus):
    """Chamar _next_patrol_step duas vezes com a mesma entrada dá a mesma saída."""
    world = world_factory()
    drone = _make_drone(world, bus, quadrant=1, position=(0, 0))

    primeira = drone._next_patrol_step((2, 3))
    segunda = drone._next_patrol_step((2, 3))
    assert primeira == segunda


def test_patrulha_dentro_do_quadrante(world_factory, bus):
    """Ao longo de vários ticks, o drone permanece dentro de seu quadrante."""
    world = world_factory()
    drone = _make_drone(world, bus, quadrant=1, position=(0, 0))
    x_min, y_min, x_max, y_max = world.grid.quadrant_bounds(1)

    for _ in range(200):
        drone.step()
        x, y = drone.position
        assert x_min <= x <= x_max
        assert y_min <= y <= y_max


def test_drone_cobre_todas_as_celulas_do_quadrante(world_factory, bus):
    """Serpentina deve eventualmente visitar cada célula do quadrante.

    Critério frouxo: após N ticks, o drone passou pela maioria das células.
    Isto amarra que o sensor não deixa lacunas sistemáticas.
    """
    world = world_factory()
    drone = _make_drone(world, bus, quadrant=1, position=(0, 0))
    x_min, y_min, x_max, y_max = world.grid.quadrant_bounds(1)
    total_celulas = (x_max - x_min + 1) * (y_max - y_min + 1)

    visitadas = {drone.position}
    for _ in range(total_celulas * 3):
        drone.step()
        visitadas.add(drone.position)

    assert len(visitadas) >= total_celulas * 0.9
