"""Testes de integração — simulação headless end-to-end.

Rodam a simulação completa (mundo + barramento + 5 agentes) por N ticks usando
seed determinística (SimulationConfig padrão = 7) e validam invariantes e
critérios avaliativos do enunciado.
"""

from __future__ import annotations

from src.bootstrap import advance_tick, initialize_state
from src.config import SimulationConfig
from src.messaging.message import MessageType


def _run(state, ticks: int) -> None:
    for _ in range(ticks):
        advance_tick(state)


def test_fluxo_basico_drone_reporta_bdi_crenca_atualizada(config_factory):
    """Drones reportam focos → BDI forma beliefs → despacha bombeiros."""
    state = initialize_state(config_factory())
    _run(state, 300)

    bdi = state["bdi"]
    world = state["world"]
    # Ao longo da simulação o mundo gera e agentes apagam focos/vítimas.
    assert len(bdi.fires_known) <= world.config.max_fires
    # Barramento teve mensagens de todos os tipos esperados entre agentes.
    tipos = {m.type for m in bdi.bus.history()}
    assert MessageType.FIRE_REPORT in tipos
    assert MessageType.FIGHT_FIRE in tipos


def test_fogos_sao_extintos_ao_longo_do_tempo(config_factory):
    """Após vários ticks, a contagem acumulada de TASK_DONE (fire) deve crescer."""
    state = initialize_state(config_factory())
    _run(state, 500)

    task_done_fires = [
        m
        for m in state["bus"].history()
        if m.type is MessageType.TASK_DONE and m.payload.get("kind") == "fire"
    ]
    assert len(task_done_fires) >= 5, (
        "Em 500 ticks com spawn determinístico, ao menos alguns focos deveriam ter sido apagados."
    )


def test_regra_excecao_exercitada_durante_simulacao(config_factory):
    """Ao longo da simulação, ao menos 1 despacho cross_quadrant deve ocorrer."""
    state = initialize_state(config_factory())
    _run(state, 600)

    cross = [
        m
        for m in state["bus"].history()
        if m.type is MessageType.FIGHT_FIRE and m.payload.get("cross_quadrant") is True
    ]
    assert len(cross) >= 1, "A regra de exceção (redirecionamento dinâmico) nunca foi exercitada."


def test_contagem_task_done_fire_bate_com_fogos_removidos(config_factory):
    """Invariante: contador de TASK_DONE(fire) recebido pelo BDI = fogos apagados pelo World."""
    state = initialize_state(config_factory())
    world = state["world"]
    fogos_spawnados_antes = 0

    # Instrumentação: conta spawn/remoção direto do mundo a cada tick.
    removidos = 0
    for _ in range(400):
        fogos_antes = set(world.fires.keys())
        advance_tick(state)
        fogos_depois = set(world.fires.keys())
        removidos += len(fogos_antes - fogos_depois)

    task_done_fires = [
        m
        for m in state["bus"].history()
        if m.type is MessageType.TASK_DONE and m.payload.get("kind") == "fire"
    ]
    assert len(task_done_fires) == removidos, (
        "Todo fogo removido do mundo deve ter gerado exatamente um TASK_DONE."
    )


def test_utility_nao_gasta_mais_passos_que_goal_para_mesmas_vitimas(config_factory, place_victim):
    """Critério avaliativo: com mesmo conjunto de vítimas, Utility ≤ Goal em passos.

    Usamos configurações com spawn de fogo zerado para isolar o comportamento
    dos socorristas, e injetamos manualmente um conjunto fixo de vítimas.
    """
    cfg = SimulationConfig(seed=7, fire_spawn_prob=0.0, victim_spawn_prob=0.0)
    state_goal = initialize_state(cfg)
    state_util = initialize_state(cfg)

    vitimas = [(2, 12), (5, 5), (15, 15), (8, 3)]
    for pos in vitimas:
        place_victim(state_goal["world"], pos)
        place_victim(state_util["world"], pos)

    # Injeta diretamente a lista completa no socorrista que queremos avaliar.
    from src.messaging.message import Message

    for st, receiver in ((state_goal, "Rescuer-Goal"), (state_util, "Rescuer-Utility")):
        st["bus"].send(
            Message(
                sender="BDI-Commander",
                receiver=receiver,
                type=MessageType.RESCUE_LIST,
                payload={"victims": vitimas},
                tick=0,
            )
        )

    # Apenas o socorrista que recebeu a lista age; o outro fica ocioso (não há spawn).
    for _ in range(1500):
        state_goal["goal_rescuer"].step()
        state_util["utility_rescuer"].step()
        state_goal["world"].tick += 1
        state_util["world"].tick += 1
        if (
            not state_goal["world"].victims
            and state_goal["goal_rescuer"].carrying is None
            and not state_util["world"].victims
            and state_util["utility_rescuer"].carrying is None
        ):
            break

    passos_goal = state_goal["metrics"].for_agent("Rescuer-Goal").steps
    passos_util = state_util["metrics"].for_agent("Rescuer-Utility").steps

    assert passos_util <= passos_goal, (
        f"Utility deveria gastar ≤ passos que Goal para o mesmo conjunto: "
        f"Goal={passos_goal}, Utility={passos_util}"
    )
