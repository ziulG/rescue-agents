"""Comandante Central — Arquitetura BDI.

Implementa explicitamente as funções do ciclo BDI:
    → Belief Revision Function (FRC)
    → Option Generation Function (FGO)
    → Filter (deliberação)
    → Action

Crenças (Beliefs)
    - fires_known        : focos de incêndio reportados, com tick de descoberta.
    - victims_known      : vítimas reportadas, com tick de descoberta.
    - assigned_fires     : intenção ativa por foco (fire_pos → firefighter_id).
    - assigned_victims   : vítima → socorrista responsável.
    - busy_firefighters  : bombeiros com intenção ativa (independente do status reportado).
    - agent_status       : última informação de status enviada por cada agente.

Desejos (Desires)
    - EXTINGUISH_ALL_FIRES
    - RESCUE_ALL_VICTIMS

Intenções (Intentions)
    - Planos de incêndio (despacho 1:1 por quadrante; redirecionamento dinâmico
      quando o quadrante tem ≥ 2 focos).
    - Planos de resgate (divisão alternada de vítimas entre Socorrista de
      Objetivos e Socorrista de Utilidade — comparação justa).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import TYPE_CHECKING

from ..environment.grid import Position
from ..messaging.message import Message, MessageType
from ..messaging.message_bus import MessageBus
from .base_agent import COMMANDER_ID, AgentStatus

if TYPE_CHECKING:
    from ..environment.world import World


class Desire(Enum):
    EXTINGUISH_ALL_FIRES = auto()
    RESCUE_ALL_VICTIMS = auto()


@dataclass
class FirefighterRecord:
    agent_id: str
    home_quadrant: int


@dataclass
class FireIntention:
    fire_position: Position
    firefighter_id: str
    cross_quadrant: bool
    issued_tick: int


@dataclass
class RescueIntention:
    rescuer_id: str
    victims: list[Position] = field(default_factory=list)


class BDICommander:
    """O cérebro central, não fica nos quadrantes, opera só por mensagens."""

    id = COMMANDER_ID

    def __init__(
        self,
        bus: MessageBus,
        world: "World",
        firefighters: list[FirefighterRecord],
        goal_rescuer_id: str,
        utility_rescuer_id: str,
    ) -> None:
        self.bus = bus
        self.world = world
        self.firefighters = {ff.agent_id: ff for ff in firefighters}
        self.goal_rescuer_id = goal_rescuer_id
        self.utility_rescuer_id = utility_rescuer_id

        # Beliefs
        self.fires_known: dict[Position, int] = {}
        self.victims_known: dict[Position, int] = {}
        self.assigned_fires: dict[Position, str] = {}
        self.assigned_victims: dict[Position, str] = {}
        self.busy_firefighters: set[str] = set()
        self.agent_status: dict[str, str] = {}
        # Focos cuja rota foi bloqueada por fronteira —> próxima reatribuição
        # precisa autorizar o desvio (cross_quadrant=True) para quebrar o laço
        # abandono -> reatribuição -> abandono.
        self.abandoned_fires: set[Position] = set()

        # Desires (fixos no escopo deste trabalho)
        self.desires: tuple[Desire, ...] = (
            Desire.EXTINGUISH_ALL_FIRES,
            Desire.RESCUE_ALL_VICTIMS,
        )

        # Intentions geradas em cada ciclo
        self.pending_fire_intentions: list[FireIntention] = []
        self.pending_rescue_intentions: list[RescueIntention] = []

        # Métrica auxiliar: contador alternado para divisão justa de vítimas.
        self._next_rescuer_is_goal = True

        self.bus.register(self.id)

    # Ciclo BDI
    def step(self) -> None:
        messages = self.bus.inbox(self.id)
        self.belief_revision(messages)
        self.option_generation()
        self.filter()
        self.act()

    # 1. FRC
    def belief_revision(self, messages: list[Message]) -> None:
        """Atualiza crenças com base nas mensagens recém-recebidas."""
        for message in messages:
            if message.type is MessageType.FIRE_REPORT:
                position = tuple(message.payload["position"])  # type: ignore[arg-type]
                if self.world.is_fire(position) and position not in self.fires_known:
                    self.fires_known[position] = message.tick
            elif message.type is MessageType.VICTIM_REPORT:
                position = tuple(message.payload["position"])  # type: ignore[arg-type]
                if self.world.is_victim(position) and position not in self.victims_known:
                    self.victims_known[position] = message.tick
            elif message.type is MessageType.STATUS_UPDATE:
                self.agent_status[message.sender] = message.payload.get("status", "")
                if (
                    message.sender in self.firefighters
                    and message.payload.get("status") == AgentStatus.IDLE.name
                ):
                    self.busy_firefighters.discard(message.sender)
            elif message.type is MessageType.TASK_DONE:
                kind = message.payload.get("kind")
                position = tuple(message.payload["position"])  # type: ignore[arg-type]
                if kind == "fire":
                    self.fires_known.pop(position, None)
                    self.assigned_fires.pop(position, None)
                    self.abandoned_fires.discard(position)
                    self.busy_firefighters.discard(message.sender)
                elif kind == "rescue":
                    self.victims_known.pop(position, None)
                    self.assigned_victims.pop(position, None)
            elif message.type is MessageType.TASK_ABANDONED:
                # Bombeiro devolveu a intenção (rota inviável / fronteira bloqueada).
                # Libera o foco e marca-o como carente de permissão para desvio,
                # para que a próxima reatribuição autorize cross_quadrant.
                if message.payload.get("kind") == "fire":
                    position = tuple(message.payload["position"])  # type: ignore[arg-type]
                    self.assigned_fires.pop(position, None)
                    self.abandoned_fires.add(position)
                    self.busy_firefighters.discard(message.sender)

        # Reconciliação com o mundo: descarta crenças sobre eventos já resolvidos.
        for fire in list(self.fires_known):
            if not self.world.is_fire(fire):
                self.fires_known.pop(fire, None)
                self.assigned_fires.pop(fire, None)
                self.abandoned_fires.discard(fire)
        for victim in list(self.victims_known):
            if not self.world.is_victim(victim):
                self.victims_known.pop(victim, None)
                self.assigned_victims.pop(victim, None)

    # 2. FGO
    def option_generation(self) -> None:
        """Identifica oportunidades de novas intenções (fogos sem despacho, vítimas novas)."""
        self._unassigned_fires = [
            fire for fire in self.fires_known if fire not in self.assigned_fires
        ]
        self._unassigned_victims = [
            victim for victim in self.victims_known if victim not in self.assigned_victims
        ]

    # 3. Filter (deliberação)
    def filter(self) -> None:
        """Função filtro: gera intenções compatíveis com crenças e desejos."""
        self.pending_fire_intentions.clear()
        self.pending_rescue_intentions.clear()

        # Plano de Incêndio (com regra de redirecionamento dinâmico)
        fires_per_quadrant: dict[int, list[Position]] = {}
        for fire in self._unassigned_fires:
            fires_per_quadrant.setdefault(self.world.grid.quadrant_of(fire), []).append(fire)

        for quadrant, fires in fires_per_quadrant.items():
            home_ff = self._firefighter_of_quadrant(quadrant)

            # Caso simples: o bombeiro local cuida do primeiro foco do seu quadrante.
            if home_ff and home_ff not in self.busy_firefighters and fires:
                fire = fires.pop(0)
                # Se o foco foi abandonado antes por rota bloqueada, autoriza o desvio
                # pela fronteira — caso contrário volta a abandonar em seguida.
                needs_detour = fire in self.abandoned_fires
                self._issue_fire_intention(fire, home_ff, cross_quadrant=needs_detour)

            # Regra de exceção: focos extras no mesmo quadrante demandam ajuda externa.
            for fire in fires:
                helper = self._pick_idle_helper(exclude=home_ff)
                if helper is None:
                    continue
                self._issue_fire_intention(fire, helper, cross_quadrant=True)

        # Plano de Resgate (divisão alternada)
        new_for_goal: list[Position] = []
        new_for_utility: list[Position] = []
        for victim in self._unassigned_victims:
            if self._next_rescuer_is_goal:
                new_for_goal.append(victim)
                self.assigned_victims[victim] = self.goal_rescuer_id
            else:
                new_for_utility.append(victim)
                self.assigned_victims[victim] = self.utility_rescuer_id
            self._next_rescuer_is_goal = not self._next_rescuer_is_goal

        if new_for_goal:
            self.pending_rescue_intentions.append(
                RescueIntention(rescuer_id=self.goal_rescuer_id, victims=new_for_goal)
            )
        if new_for_utility:
            self.pending_rescue_intentions.append(
                RescueIntention(rescuer_id=self.utility_rescuer_id, victims=new_for_utility)
            )

    # 4. Action
    def act(self) -> None:
        for intention in self.pending_fire_intentions:
            self.bus.send(
                Message(
                    sender=self.id,
                    receiver=intention.firefighter_id,
                    type=MessageType.FIGHT_FIRE,
                    payload={
                        "position": intention.fire_position,
                        "cross_quadrant": intention.cross_quadrant,
                    },
                    tick=self.world.tick,
                )
            )
        for intention in self.pending_rescue_intentions:
            self.bus.send(
                Message(
                    sender=self.id,
                    receiver=intention.rescuer_id,
                    type=MessageType.RESCUE_LIST,
                    payload={"victims": intention.victims},
                    tick=self.world.tick,
                )
            )

    # Helpers
    def _firefighter_of_quadrant(self, quadrant: int) -> str | None:
        for ff in self.firefighters.values():
            if ff.home_quadrant == quadrant:
                return ff.agent_id
        return None

    def _pick_idle_helper(self, exclude: str | None) -> str | None:
        for ff in self.firefighters.values():
            if ff.agent_id == exclude:
                continue
            if ff.agent_id not in self.busy_firefighters:
                return ff.agent_id
        return None

    def _issue_fire_intention(self, fire: Position, ff_id: str, *, cross_quadrant: bool) -> None:
        self.assigned_fires[fire] = ff_id
        self.busy_firefighters.add(ff_id)
        self.pending_fire_intentions.append(
            FireIntention(
                fire_position=fire,
                firefighter_id=ff_id,
                cross_quadrant=cross_quadrant,
                issued_tick=self.world.tick,
            )
        )

    # Snapshots para a UI
    def snapshot(self) -> dict[str, object]:
        return {
            "fires_known": len(self.fires_known),
            "victims_known": len(self.victims_known),
            "fire_intentions": len(self.assigned_fires),
            "rescue_intentions": len(self.assigned_victims),
            "busy_firefighters": sorted(self.busy_firefighters),
        }
