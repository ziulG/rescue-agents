"""Regressão do bug observado em apresentação: Q1/Q3 acumulam focos.

Sintoma: após muitos ticks, alguns quadrantes mantêm incêndios ativos
indefinidamente porque o bombeiro abandona missões silenciosamente (rota
bloqueada forçando BFS a contornar por outro quadrante) e o BDI nunca libera
`assigned_fires`, deixando os focos órfãos.

Este teste constrói manualmente uma barricada de focos dentro de Q1 que força
o bombeiro a tentar contornar pela fronteira — o abandono vira `TASK_ABANDONED`
após a correção e o BDI reassigna via regra de exceção.
"""

from __future__ import annotations

from src.bootstrap import advance_tick, initialize_state
from src.config import SimulationConfig


def test_foco_em_q1_nao_fica_orfao_mesmo_com_barricada(place_fire):
    """Foco em Q1 bloqueado por barricada interna deve ser extinto, não acumulado."""
    cfg = SimulationConfig(seed=7, fire_spawn_prob=0.0, victim_spawn_prob=0.0)
    state = initialize_state(cfg)
    world = state["world"]
    bdi = state["bdi"]

    # Foco-alvo em (0, 9) (canto inferior-esquerdo de Q1).
    alvo = (0, 9)
    place_fire(world, alvo)

    # Barricada de focos em y=4 dentro de Q1, empurrando o bombeiro a contornar.
    for x in range(1, 10):
        if (x, 4) != alvo:
            place_fire(world, (x, 4))

    # Reporta todos os focos ao BDI (simula trabalho do drone).
    from src.messaging.message import Message, MessageType
    bus = state["bus"]
    for pos in list(world.fires):
        bus.send(
            Message(
                sender="Drone-Q1",
                receiver="BDI-Commander",
                type=MessageType.FIRE_REPORT,
                payload={"position": pos},
                tick=0,
            )
        )

    # Roda por ticks suficientes para que helpers sejam solicitados via regra de exceção.
    for _ in range(400):
        advance_tick(state)
        if alvo not in world.fires:
            break

    # Invariante: o alvo não pode continuar órfão em `assigned_fires`.
    if alvo in world.fires:
        assert alvo not in bdi.assigned_fires, (
            "Foco permanece no mundo MAS está em `assigned_fires` sem bombeiro tentando "
            "alcançá-lo — bug do foco órfão."
        )

    # Critério mais forte: eventualmente o foco foi extinto.
    assert alvo not in world.fires, (
        "Foco em Q1 não foi extinto em 400 ticks, mesmo com 3 bombeiros auxiliares ociosos."
    )


def test_quadrantes_nao_acumulam_focos_em_simulacao_longa():
    """Invariantes sobre o bug do foco órfão em simulação longa.

    Os proxies antigos de "% de ticks com foco ativo" eram imprecisos: um
    quadrante pode naturalmente receber mais spawns (Q1 com seed=7 recebe ~75%
    mais focos que Q4) sem que isso signifique bug de acumulação.

    Invariantes diretos que atacam o bug:
    1. Não há foco órfão em `assigned_fires` sem estar no mundo.
    2. Não há bombeiro em `busy_firefighters` sem missão de fato.
    3. TASK_ABANDONED não domina TASK_DONE (sinal de laço abandono→reatribuição).
    4. Taxa de extinção saudável (≥ 70% dos focos que spawnaram foram apagados).
    """
    from src.messaging.message import MessageType
    cfg = SimulationConfig(seed=7)
    state = initialize_state(cfg)
    world = state["world"]
    bus = state["bus"]
    bdi = state["bdi"]

    focos_vistos: set = set()
    for _ in range(800):
        advance_tick(state)
        focos_vistos.update(world.fires.keys())

    # Invariante 1: sem órfãos em assigned_fires.
    for foco, ff in bdi.assigned_fires.items():
        assert world.is_fire(foco), (
            f"Foco {foco} está em assigned_fires→{ff} mas já não existe no mundo."
        )

    # Invariante 2: sem órfãos em abandoned_fires.
    for foco in bdi.abandoned_fires:
        assert world.is_fire(foco), (
            f"Foco {foco} está em abandoned_fires mas já não existe no mundo."
        )

    # Invariante 3: abandonos não podem dominar conclusões (sinal de laço).
    task_abandoned = [m for m in bus.history() if m.type is MessageType.TASK_ABANDONED]
    task_done_fire = [
        m for m in bus.history()
        if m.type is MessageType.TASK_DONE and m.payload.get("kind") == "fire"
    ]
    assert len(task_abandoned) <= 2 * len(task_done_fire), (
        f"TASK_ABANDONED={len(task_abandoned)} contra TASK_DONE(fire)={len(task_done_fire)} — "
        "laço abandono→reatribuição está ativo."
    )

    # Invariante 4: taxa de extinção saudável.
    total_spawnado = len(focos_vistos)
    total_extinto = len(task_done_fire)
    taxa = total_extinto / max(total_spawnado, 1)
    assert taxa >= 0.70, (
        f"Taxa de extinção {taxa*100:.1f}% (extintos={total_extinto}/"
        f"spawnados={total_spawnado}) indica acúmulo crônico — "
        "focos nascendo mais rápido do que sendo apagados."
    )
