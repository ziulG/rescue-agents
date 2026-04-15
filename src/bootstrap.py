"""Construção do sistema multiagente sem dependência de renderização.

Este módulo existe para que testes automatizados (e futuras variações headless)
possam instanciar o mundo, o barramento e todos os agentes sem inicializar o
Pygame. O `main.py` reaproveita `build_simulation` exatamente como antes.
"""

from __future__ import annotations

from .agents.bdi_commander import BDICommander, FirefighterRecord
from .agents.drone import Drone
from .agents.firefighter import Firefighter
from .agents.goal_rescuer import GoalRescuer
from .agents.utility_rescuer import UtilityRescuer
from .config import SimulationConfig
from .environment.world import World
from .messaging.message_bus import MessageBus
from .metrics.performance import PerformanceTracker


def build_simulation(config: SimulationConfig):
    """Instancia o mundo, o barramento e todos os agentes prontos para rodar."""
    world = World(config=config)
    bus = MessageBus()
    metrics = PerformanceTracker(start_tick=0)

    drones: list[Drone] = []
    for q in range(1, 5):
        x_min, y_min, _, _ = world.grid.quadrant_bounds(q)
        drones.append(
            Drone(
                agent_id=f"Drone-Q{q}",
                quadrant=q,
                position=(x_min, y_min),
                bus=bus,
                world=world,
                metrics=metrics,
            )
        )

    firefighters: list[Firefighter] = []
    for q in range(1, 5):
        center = world.grid.quadrant_center(q)
        firefighters.append(
            Firefighter(
                agent_id=f"Firefighter-Q{q}",
                home_quadrant=q,
                position=center,
                bus=bus,
                world=world,
                metrics=metrics,
            )
        )

    goal_rescuer = GoalRescuer(
        agent_id="Rescuer-Goal",
        position=world.hospital,
        bus=bus,
        world=world,
        metrics=metrics,
    )
    utility_rescuer = UtilityRescuer(
        agent_id="Rescuer-Utility",
        position=world.hospital,
        bus=bus,
        world=world,
        metrics=metrics,
    )

    bdi = BDICommander(
        bus=bus,
        world=world,
        firefighters=[
            FirefighterRecord(ff.id, ff.home_quadrant) for ff in firefighters
        ],
        goal_rescuer_id=goal_rescuer.id,
        utility_rescuer_id=utility_rescuer.id,
    )

    return world, bus, metrics, drones, firefighters, goal_rescuer, utility_rescuer, bdi


def advance_tick(state: dict) -> None:
    """Um tick lógico do sistema: mundo → drones → BDI → executores → métricas."""
    world: World = state["world"]
    world.update()

    for drone in state["drones"]:
        drone.step()

    state["bdi"].step()

    for ff in state["firefighters"]:
        ff.step()
    state["goal_rescuer"].step()
    state["utility_rescuer"].step()

    state["metrics"].update_derived(world.tick)


def initialize_state(config: SimulationConfig) -> dict:
    """Monta o dicionário de estado que o loop principal e os testes compartilham."""
    world, bus, metrics, drones, firefighters, goal_rescuer, utility_rescuer, bdi = build_simulation(config)
    agents = [*drones, *firefighters, goal_rescuer, utility_rescuer]
    return {
        "world": world,
        "bus": bus,
        "metrics": metrics,
        "drones": drones,
        "firefighters": firefighters,
        "goal_rescuer": goal_rescuer,
        "utility_rescuer": utility_rescuer,
        "bdi": bdi,
        "agents": agents,
    }
