"""Construção do sistema multiagente sem dependência de renderização.

Este módulo existe para que testes automatizados (e futuras variações headless)
possam instanciar o mundo, o barramento e todos os agentes sem inicializar o
Pygame. O `main.py` reaproveita `build_simulation` exatamente como antes.

Três funções públicas:
    - `build_simulation(config)`: cria TODOS os objetos (mundo, bus,
      métricas, 4 drones, 4 bombeiros, 2 socorristas, 1 BDI).
    - `advance_tick(state)`: avança UM passo lógico da simulação,
      chamando `step()` em cada agente na ordem correta.
    - `initialize_state(config)`: atalho que combina `build_simulation`
      com um dicionário pronto para ser consumido pelo loop principal.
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
    """Instancia o mundo, o barramento e todos os agentes prontos para rodar.

    Sequência de criação (importa):
        1) `World`: a grade e o estado dinâmico.
        2) `MessageBus`: canal de comunicação.
        3) `PerformanceTracker`: contador de métricas.
        4) 4 `Drone` (1 por quadrante), posicionados no canto superior-
           esquerdo do respectivo quadrante.
        5) 4 `Firefighter` (1 por quadrante), posicionados no centro
           do seu quadrante.
        6) 2 socorristas (`GoalRescuer` e `UtilityRescuer`), ambos
           começando NO HOSPITAL (centro do mapa).
        7) `BDICommander`, que recebe referências de todos os
           executores para poder despachá-los.
    """
    # 1-3) Infraestrutura.
    world = World(config=config)
    bus = MessageBus()
    metrics = PerformanceTracker(start_tick=0)

    # 4) Um drone por quadrante (Q1..Q4), posicionado no canto "zero"
    # do quadrante (ponto inicial da serpentina de patrulha).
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

    # 5) Um bombeiro por quadrante, começando no centro deste (ponto
    # equidistante de qualquer novo incêndio no quadrante).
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

    # 6) Socorristas. Começam no hospital porque a jornada típica
    # é "sair do hospital → buscar vítima → voltar ao hospital".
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

    # 7) BDI por último — ele depende das fichas dos bombeiros e dos
    # ids dos socorristas. Note que passamos `FirefighterRecord`
    # (leve) em vez das instâncias completas; o BDI não precisa
    # acessar o bombeiro diretamente, só mandar mensagens.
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
    """Um tick lógico do sistema: mundo → drones → BDI → executores → métricas.

    A ORDEM IMPORTA. Veja por que cada passo está nesta posição:

    1) `world.update()`: primeiro o mundo gira (sorteia novos fogos/
       vítimas). Assim, o que for detectado pelos drones neste tick já
       inclui os eventos recém-criados.

    2) Drones: cada drone vê o que há ao redor e envia FIRE_REPORT /
       VICTIM_REPORT para o BDI. Os relatórios entram na caixa postal
       do BDI e ficam disponíveis JÁ no próximo passo (mesmo tick).

    3) BDI: processa TODOS os relatórios acumulados, revisa crenças,
       gera opções, filtra → gera intenções → envia FIGHT_FIRE e
       RESCUE_LIST. Essas mensagens caem nas caixas postais dos
       bombeiros/socorristas.

    4) Bombeiros: leem seus despachos e dão um passo (apagar fogo ou
       andar).

    5) Socorristas: idem.

    6) Métricas: recalcula valores derivados (tempo médio por resgate).

    Efeito colateral dessa ordem: uma mensagem enviada no passo N é
    LIDA no mesmo tick pelo destinatário, desde que o destinatário
    venha DEPOIS no roteiro. Se o BDI manda FIGHT_FIRE, o bombeiro
    já recebe nesse tick. Mas se um bombeiro mandasse STATUS_UPDATE
    para o BDI, o BDI só veria no próximo tick.
    """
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
    """Monta o dicionário de estado que o loop principal e os testes compartilham.

    O dicionário retornado é o "contêiner" que o `main.py` passa
    adiante a cada frame — tanto para o renderizador (que lê
    `world` e `agents`) quanto para o `advance_tick` (que precisa
    de tudo).
    """
    world, bus, metrics, drones, firefighters, goal_rescuer, utility_rescuer, bdi = build_simulation(config)
    # `agents` é uma lista linear com TODOS os agentes físicos (drones +
    # bombeiros + socorristas). O BDI não entra aqui por não ter posição.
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
