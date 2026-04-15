"""BDI Commander — Comandante Central.

Amarra o ciclo BDI (FRC → FGO → Filtro → Ação) e as regras de despacho:
    - 1 foco em Q → bombeiro local (cross_quadrant=False);
    - 2+ focos em Q → bombeiro local + helper externo (cross_quadrant=True);
    - TASK_DONE limpa crenças e libera bombeiro;
    - STATUS_UPDATE=IDLE libera bombeiro de busy_firefighters;
    - TASK_ABANDONED libera foco para reatribuição (regressão do bug).

Injetamos mensagens diretamente no barramento para isolar a lógica deliberativa
do Comandante, sem depender do comportamento de drones/bombeiros reais.
"""

from __future__ import annotations

import pytest

from src.agents.base_agent import AgentStatus, COMMANDER_ID
from src.agents.bdi_commander import BDICommander, FirefighterRecord
from src.config import SimulationConfig
from src.environment.cell import CellType
from src.environment.world import World
from src.messaging.message import Message, MessageType
from src.messaging.message_bus import MessageBus


def _build_bdi(world, bus):
    records = [FirefighterRecord(f"Firefighter-Q{q}", q) for q in range(1, 5)]
    for ff in records:
        bus.register(ff.agent_id)
    bdi = BDICommander(
        bus=bus,
        world=world,
        firefighters=records,
        goal_rescuer_id="Rescuer-Goal",
        utility_rescuer_id="Rescuer-Utility",
    )
    bus.register("Rescuer-Goal")
    bus.register("Rescuer-Utility")
    return bdi


def _inject(bus, sender, type_, **payload):
    bus.send(Message(sender=sender, receiver=COMMANDER_ID, type=type_, payload=payload, tick=0))


def test_fire_report_adiciona_crenca(world_factory, bus, place_fire):
    world = world_factory()
    bdi = _build_bdi(world, bus)
    place_fire(world, (2, 2))
    _inject(bus, "Drone-Q1", MessageType.FIRE_REPORT, position=(2, 2))

    bdi.step()

    assert (2, 2) in bdi.fires_known


def test_victim_report_adiciona_crenca(world_factory, bus, place_victim):
    world = world_factory()
    bdi = _build_bdi(world, bus)
    place_victim(world, (5, 5))
    _inject(bus, "Drone-Q1", MessageType.VICTIM_REPORT, position=(5, 5))

    bdi.step()

    assert (5, 5) in bdi.victims_known


def test_task_done_fogo_remove_crencas(world_factory, bus, place_fire):
    world = world_factory()
    bdi = _build_bdi(world, bus)
    place_fire(world, (2, 2))
    _inject(bus, "Drone-Q1", MessageType.FIRE_REPORT, position=(2, 2))
    bdi.step()

    # Simula bombeiro apagando o fogo e notificando.
    world.remove_fire((2, 2))
    _inject(bus, "Firefighter-Q1", MessageType.TASK_DONE, kind="fire", position=(2, 2))
    bdi.step()

    assert (2, 2) not in bdi.fires_known
    assert (2, 2) not in bdi.assigned_fires
    assert "Firefighter-Q1" not in bdi.busy_firefighters


def test_status_idle_libera_bombeiro(world_factory, bus, place_fire):
    world = world_factory()
    bdi = _build_bdi(world, bus)
    place_fire(world, (2, 2))
    _inject(bus, "Drone-Q1", MessageType.FIRE_REPORT, position=(2, 2))
    bdi.step()
    assert "Firefighter-Q1" in bdi.busy_firefighters

    _inject(bus, "Firefighter-Q1", MessageType.STATUS_UPDATE, status=AgentStatus.IDLE.name)
    bdi.step()

    assert "Firefighter-Q1" not in bdi.busy_firefighters


def test_plano_incendio_bombeiro_local(world_factory, bus, place_fire):
    """1 foco em Q1 → FF1 recebe FIGHT_FIRE com cross_quadrant=False."""
    world = world_factory()
    bdi = _build_bdi(world, bus)
    place_fire(world, (2, 2))
    _inject(bus, "Drone-Q1", MessageType.FIRE_REPORT, position=(2, 2))

    bdi.step()

    msgs = bus.inbox("Firefighter-Q1")
    fight = [m for m in msgs if m.type is MessageType.FIGHT_FIRE]
    assert len(fight) == 1
    assert fight[0].payload["cross_quadrant"] is False
    assert fight[0].payload["position"] == (2, 2)


def test_regra_excecao_despacha_helper_com_cross_quadrant(world_factory, bus, place_fire):
    """2 focos em Q1 → FF1 + helper cross_quadrant=True."""
    world = world_factory()
    bdi = _build_bdi(world, bus)
    place_fire(world, (2, 2))
    place_fire(world, (3, 3))
    _inject(bus, "Drone-Q1", MessageType.FIRE_REPORT, position=(2, 2))
    _inject(bus, "Drone-Q1", MessageType.FIRE_REPORT, position=(3, 3))

    bdi.step()

    fight_q1 = [m for m in bus.inbox("Firefighter-Q1") if m.type is MessageType.FIGHT_FIRE]
    helpers = []
    for q in (2, 3, 4):
        helpers.extend(
            m for m in bus.inbox(f"Firefighter-Q{q}") if m.type is MessageType.FIGHT_FIRE
        )
    assert len(fight_q1) == 1
    assert fight_q1[0].payload["cross_quadrant"] is False
    assert len(helpers) >= 1
    assert all(m.payload["cross_quadrant"] is True for m in helpers)


def test_divisao_alternada_de_vitimas(world_factory, bus, place_victim):
    """Primeira vítima vai para Goal, segunda para Utility, alternando."""
    world = world_factory()
    bdi = _build_bdi(world, bus)
    v1 = (1, 1)
    v2 = (2, 1)
    place_victim(world, v1)
    place_victim(world, v2)
    _inject(bus, "Drone-Q1", MessageType.VICTIM_REPORT, position=v1)
    _inject(bus, "Drone-Q1", MessageType.VICTIM_REPORT, position=v2)

    bdi.step()

    listas_goal = [m.payload["victims"] for m in bus.inbox("Rescuer-Goal") if m.type is MessageType.RESCUE_LIST]
    listas_util = [m.payload["victims"] for m in bus.inbox("Rescuer-Utility") if m.type is MessageType.RESCUE_LIST]
    all_goal = [v for lst in listas_goal for v in lst]
    all_util = [v for lst in listas_util for v in lst]
    assert set(all_goal) | set(all_util) == {v1, v2}
    assert set(all_goal).isdisjoint(set(all_util))


def test_foco_abandonado_volta_para_fila(world_factory, bus, place_fire):
    """Regressão: TASK_ABANDONED deve provocar reatribuição com cross_quadrant=True.

    Cenário: BDI despacha FF1 para um foco, mas FF1 envia TASK_ABANDONED porque
    a rota foi bloqueada. No próximo ciclo, o foco deve voltar à fila de
    despacho — o BDI emite nova FIGHT_FIRE autorizando o desvio pela fronteira
    (cross_quadrant=True) para quebrar o laço abandono→reatribuição.
    """
    world = world_factory()
    bdi = _build_bdi(world, bus)
    foco = (2, 2)
    place_fire(world, foco)
    _inject(bus, "Drone-Q1", MessageType.FIRE_REPORT, position=foco)
    bdi.step()

    assert foco in bdi.assigned_fires
    assigned_to = bdi.assigned_fires[foco]
    bus.inbox(assigned_to)  # drena o 1º FIGHT_FIRE

    assert hasattr(MessageType, "TASK_ABANDONED"), (
        "MessageType.TASK_ABANDONED é necessário para sinalizar abandono; sem ele "
        "o BDI não consegue liberar o foco para reatribuição."
    )
    _inject(
        bus,
        assigned_to,
        MessageType.TASK_ABANDONED,
        kind="fire",
        position=foco,
        reason="cross_quadrant_denied",
    )
    bdi.step()

    # Invariante crítico: o foco foi reatribuído (não ficou órfão em `assigned_fires`
    # sem ninguém indo apagá-lo) e a nova ordem autoriza o desvio.
    assert foco in bdi.fires_known, "Foco continua conhecido pelo BDI."
    fight_msgs = [
        m for m in bus.history()
        if m.type is MessageType.FIGHT_FIRE and m.payload.get("position") == foco
    ]
    assert len(fight_msgs) >= 2, (
        "BDI deveria ter emitido nova FIGHT_FIRE após o abandono — "
        f"encontrei {len(fight_msgs)}: {fight_msgs}"
    )
    assert fight_msgs[-1].payload["cross_quadrant"] is True, (
        "Reatribuição após abandono precisa autorizar cross_quadrant para quebrar o laço."
    )


def test_reconciliacao_remove_fogo_apagado_externamente(world_factory, bus, place_fire):
    """Se o fogo deixa de existir no mundo, as crenças devem ser limpas."""
    world = world_factory()
    bdi = _build_bdi(world, bus)
    place_fire(world, (2, 2))
    _inject(bus, "Drone-Q1", MessageType.FIRE_REPORT, position=(2, 2))
    bdi.step()

    world.remove_fire((2, 2))
    bdi.step()

    assert (2, 2) not in bdi.fires_known
    assert (2, 2) not in bdi.assigned_fires
