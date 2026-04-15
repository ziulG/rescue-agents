"""Comandante Central — Arquitetura BDI (Aula 04).

**ESTE É O CORAÇÃO DO PROJETO.** O BDI é o agente mais sofisticado da
simulação; é ele quem orquestra todos os outros. Toda a pergunta que o
professor pode fazer sobre "como o sistema decide o que fazer" cai
aqui.

O que significa BDI?
    - B (Beliefs / Crenças): o que o agente ACREDITA sobre o mundo.
      Funciona como a "memória" — crenças são atualizadas conforme
      mensagens chegam e o mundo muda.
    - D (Desires / Desejos): o que o agente QUER alcançar, em termos
      gerais. Aqui são fixos: "apagar todos os incêndios" e "resgatar
      todas as vítimas".
    - I (Intentions / Intenções): os planos CONCRETOS que o agente
      se comprometeu a executar. São resultado de filtrar os desejos
      pelas crenças (desejo + crença viável = intenção).

Ciclo BDI clássico (executado a cada tick):
    1. Belief Revision (FRC) → atualiza crenças lendo mensagens.
    2. Option Generation (FGO) → lista oportunidades (focos e vítimas
       sem despacho).
    3. Filter → transforma oportunidades em intenções, aplicando regras
       táticas (quem cuida do quê).
    4. Action → envia as mensagens que concretizam as intenções.

Analogia: o BDI é como um coordenador de atendimento 192. Ele recebe
chamados (beliefs: "há fogo em X"), mantém em mente quem está onde
(busy_firefighters), decide qual unidade manda para cada ocorrência
(filter) e dispara o rádio (act) com a ordem.

Regras táticas implementadas aqui:
    A) **Um bombeiro por quadrante**: cada foco é atendido pelo
       bombeiro do mesmo quadrante, sem cruzar fronteiras.
    B) **Redirecionamento dinâmico**: se um quadrante tem ≥ 2 focos
       simultâneos, o BDI recruta um bombeiro OCIOSO de outro
       quadrante e autoriza a travessia (`cross_quadrant=True`).
    C) **Alocação alternada entre socorristas**: cada vítima nova é
       atribuída, alternadamente, ao socorrista de Objetivos ou ao
       de Utilidade. Isso divide o total de vítimas pela metade e
       permite comparar as duas arquiteturas de forma justa.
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
    """Desejos gerais e imutáveis do comandante.

    Em um BDI mais elaborado poderíamos ter muitos desejos com
    prioridades variáveis. Aqui, para a disciplina, eles são fixos.
    """
    EXTINGUISH_ALL_FIRES = auto()
    RESCUE_ALL_VICTIMS = auto()


@dataclass
class FirefighterRecord:
    """Ficha que o BDI mantém sobre cada bombeiro disponível."""
    agent_id: str
    home_quadrant: int


@dataclass
class FireIntention:
    """Uma intenção concreta: "bombeiro X vai apagar fogo em Y"."""
    fire_position: Position
    firefighter_id: str
    cross_quadrant: bool
    issued_tick: int


@dataclass
class RescueIntention:
    """Intenção: "socorrista R deve atender essa lista de vítimas"."""
    rescuer_id: str
    victims: list[Position] = field(default_factory=list)


class BDICommander:
    """O cérebro central, não fica nos quadrantes, opera só por mensagens.

    Observe que o BDI NÃO herda de `BaseAgent` — ele não tem posição
    física no mapa, não anda, não apaga fogo. É um "NPC administrativo"
    que só lê caixa de entrada e envia comandos.
    """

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
        # Indexa bombeiros por id para busca O(1).
        self.firefighters = {ff.agent_id: ff for ff in firefighters}
        self.goal_rescuer_id = goal_rescuer_id
        self.utility_rescuer_id = utility_rescuer_id

        # === Beliefs ===
        # Crenças sobre fogos/vítimas conhecidos (valor = tick em que
        # o evento foi reportado pela primeira vez).
        self.fires_known: dict[Position, int] = {}
        self.victims_known: dict[Position, int] = {}
        # Mapeamento evento → agente que foi designado para resolvê-lo.
        # Um foco só deve aparecer uma vez em `assigned_fires` por vez.
        self.assigned_fires: dict[Position, str] = {}
        self.assigned_victims: dict[Position, str] = {}
        # Conjunto de bombeiros com intenção ATIVA (ocupados). Mantemos
        # este conjunto separado do `agent_status` porque o status real
        # pode demorar um tick para voltar.
        self.busy_firefighters: set[str] = set()
        # Última notificação de status recebida de cada agente (só para
        # o HUD mostrar). Não é usada na lógica tática.
        self.agent_status: dict[str, str] = {}
        # Focos cuja rota foi bloqueada por fronteira —> próxima reatribuição
        # precisa autorizar o desvio (cross_quadrant=True) para quebrar o laço
        # abandono -> reatribuição -> abandono.
        # Sem isto, o ciclo nunca termina: o BDI reatribui sem permissão,
        # o bombeiro abandona de novo, e assim por diante.
        self.abandoned_fires: set[Position] = set()

        # === Desires === (fixos no escopo deste trabalho)
        self.desires: tuple[Desire, ...] = (
            Desire.EXTINGUISH_ALL_FIRES,
            Desire.RESCUE_ALL_VICTIMS,
        )

        # === Intentions === — geradas a cada ciclo pelo filter().
        self.pending_fire_intentions: list[FireIntention] = []
        self.pending_rescue_intentions: list[RescueIntention] = []

        # Flag que alterna entre Goal e Utility. True → próxima vítima
        # vai para o GoalRescuer; False → para o UtilityRescuer.
        # Métrica auxiliar: contador alternado para divisão justa de vítimas.
        self._next_rescuer_is_goal = True

        self.bus.register(self.id)

    # Ciclo BDI
    def step(self) -> None:
        """Ciclo completo BDI executado a cada tick lógico.

        Ordem CANÔNICA (não mexer):
            1. Ler a caixa postal.
            2. FRC (atualizar crenças).
            3. FGO (gerar opções).
            4. Filter (deliberar → intenções).
            5. Act (enviar mensagens).
        """
        messages = self.bus.inbox(self.id)
        self.belief_revision(messages)
        self.option_generation()
        self.filter()
        self.act()

    # 1. FRC
    def belief_revision(self, messages: list[Message]) -> None:
        """Atualiza crenças com base nas mensagens recém-recebidas.

        Esta é a FRC (Função de Revisão de Crenças). Varre cada mensagem
        e atualiza os dicionários internos. Ao final, faz uma
        "reconciliação" com o estado real do mundo — se um foco está
        registrado como conhecido mas já não existe mais no mundo (apagado
        por algum bombeiro), removemos a crença. Isso evita que o BDI
        continue planejando em cima de informações obsoletas.
        """
        for message in messages:
            if message.type is MessageType.FIRE_REPORT:
                position = tuple(message.payload["position"])  # type: ignore[arg-type]
                # Só registra se o fogo ainda existe e não era conhecido.
                # O teste `is_fire` evita registrar fogos-fantasma.
                if self.world.is_fire(position) and position not in self.fires_known:
                    self.fires_known[position] = message.tick
            elif message.type is MessageType.VICTIM_REPORT:
                position = tuple(message.payload["position"])  # type: ignore[arg-type]
                if self.world.is_victim(position) and position not in self.victims_known:
                    self.victims_known[position] = message.tick
            elif message.type is MessageType.STATUS_UPDATE:
                # Guarda o último status; se for bombeiro voltando a IDLE,
                # libera-o da lista de ocupados.
                self.agent_status[message.sender] = message.payload.get("status", "")
                if (
                    message.sender in self.firefighters
                    and message.payload.get("status") == AgentStatus.IDLE.name
                ):
                    self.busy_firefighters.discard(message.sender)
            elif message.type is MessageType.TASK_DONE:
                # Uma tarefa terminou com sucesso. Limpa as crenças
                # correspondentes.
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
        # Serve como "garbage collector" — limpa crenças órfãs que sobraram
        # por qualquer motivo (ex.: bug, desincronização).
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
        """Identifica oportunidades de novas intenções (fogos sem despacho, vítimas novas).

        A FGO (Função de Geração de Opções) NÃO decide nada ainda; apenas
        separa o que é "candidato a virar intenção". A decisão mesmo
        acontece no filter() logo a seguir.

        Aqui guardamos duas listas privadas que o filter() vai consumir.
        """
        self._unassigned_fires = [
            fire for fire in self.fires_known if fire not in self.assigned_fires
        ]
        self._unassigned_victims = [
            victim for victim in self.victims_known if victim not in self.assigned_victims
        ]

    # 3. Filter (deliberação)
    def filter(self) -> None:
        """Função filtro: gera intenções compatíveis com crenças e desejos.

        Aqui é onde as REGRAS TÁTICAS do projeto entram em ação:
            - Plano de Incêndio: um bombeiro por quadrante, com
              redirecionamento dinâmico quando um quadrante tem ≥ 2 focos.
            - Plano de Resgate: distribuição alternada entre os dois
              socorristas, para comparação justa.
        """
        # Limpa as intenções do ciclo anterior.
        self.pending_fire_intentions.clear()
        self.pending_rescue_intentions.clear()

        # === Plano de Incêndio (com regra de redirecionamento dinâmico) ===
        # Agrupa os focos não-atribuídos por quadrante.
        fires_per_quadrant: dict[int, list[Position]] = {}
        for fire in self._unassigned_fires:
            fires_per_quadrant.setdefault(self.world.grid.quadrant_of(fire), []).append(fire)

        for quadrant, fires in fires_per_quadrant.items():
            home_ff = self._firefighter_of_quadrant(quadrant)

            # Caso simples: o bombeiro local cuida do primeiro foco do seu quadrante.
            # Só despacha se ele estiver livre.
            if home_ff and home_ff not in self.busy_firefighters and fires:
                fire = fires.pop(0)
                # Se o foco foi abandonado antes por rota bloqueada, autoriza o desvio
                # pela fronteira — caso contrário volta a abandonar em seguida.
                needs_detour = fire in self.abandoned_fires
                self._issue_fire_intention(fire, home_ff, cross_quadrant=needs_detour)

            # Regra de exceção: focos extras no mesmo quadrante demandam ajuda externa.
            # Para cada foco restante, busca um bombeiro OCIOSO em qualquer
            # outro quadrante e autoriza o atravessamento de fronteira.
            for fire in fires:
                helper = self._pick_idle_helper(exclude=home_ff)
                if helper is None:
                    # Todos ocupados → esse foco vai aguardar o próximo ciclo.
                    continue
                self._issue_fire_intention(fire, helper, cross_quadrant=True)

        # === Plano de Resgate (divisão alternada) ===
        # Cada vítima nova é jogada alternadamente entre as duas listas.
        # A flag `_next_rescuer_is_goal` alterna após cada atribuição.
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
        """Materializa as intenções enviando as mensagens correspondentes.

        Este passo é puramente mecânico: transforma cada objeto de
        intenção em uma `Message` e a posta no barramento. O "pensamento"
        já aconteceu no filter.
        """
        # Cada intenção de combate vira uma FIGHT_FIRE para o bombeiro.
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
        # Cada intenção de resgate vira uma RESCUE_LIST para o socorrista.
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
        """Retorna o id do bombeiro cuja base é o quadrante dado."""
        for ff in self.firefighters.values():
            if ff.home_quadrant == quadrant:
                return ff.agent_id
        return None

    def _pick_idle_helper(self, exclude: str | None) -> str | None:
        """Procura um bombeiro OCIOSO em outros quadrantes, para ajudar.

        `exclude` é o bombeiro local (dono do quadrante) — já ocupado ou
        inexistente; não o consideramos como ajudante.
        """
        for ff in self.firefighters.values():
            if ff.agent_id == exclude:
                continue
            if ff.agent_id not in self.busy_firefighters:
                return ff.agent_id
        return None

    def _issue_fire_intention(self, fire: Position, ff_id: str, *, cross_quadrant: bool) -> None:
        """Registra uma nova intenção de combate e marca o bombeiro como ocupado."""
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
        """Resumo numérico do estado interno, consumido pelo HUD.

        Não é parte da lógica BDI — é só uma exposição de telemetria
        para quem estiver assistindo a simulação.
        """
        return {
            "fires_known": len(self.fires_known),
            "victims_known": len(self.victims_known),
            "fire_intentions": len(self.assigned_fires),
            "rescue_intentions": len(self.assigned_victims),
            "busy_firefighters": sorted(self.busy_firefighters),
        }
