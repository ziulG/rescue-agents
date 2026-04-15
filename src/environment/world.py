"""Estado completo do mundo: grade + eventos dinâmicos.

Este módulo junta a grade estática (o "tabuleiro") com tudo que muda ao
longo do tempo: onde estão os incêndios, onde estão as vítimas, em que
tick estamos, onde fica o hospital e a semente do gerador aleatório.

Analogia: se o `grid.py` é o tabuleiro, o `world.py` é o "árbitro do
jogo" — ele avança o relógio e sorteia novos eventos a cada rodada.

Dois mecanismos importantes para a apresentação:
    1) Spawn estocástico: a cada tick, pode aparecer um novo foco de
       fogo ou uma nova vítima, respeitando probabilidades e limites
       definidos em `SimulationConfig`.
    2) Mutação de célula: quando um bombeiro apaga fogo ou um
       socorrista resgata uma vítima, a célula volta a ficar EMPTY.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from ..config import SimulationConfig
from .cell import CellType
from .grid import Grid, Position


@dataclass
class World:
    """Estado global da simulação.

    Campos principais:
        config: parâmetros imutáveis (tamanho do mapa, taxas de spawn...).
        grid: a matriz de células (o "tabuleiro").
        fires: dicionário {posição: tick em que apareceu}. Permite saber
               rapidamente onde há fogo sem varrer a grade inteira.
        victims: mesmo esquema, mas para vítimas.
        hospital: posição fixa (centro do mapa) para onde os socorristas
                  levam as vítimas resgatadas.
        tick: contador interno de passos lógicos.
        _rng: gerador aleatório dedicado, com semente configurável — é o
              que garante que a mesma simulação possa ser reproduzida.
    """

    config: SimulationConfig
    grid: Grid = field(init=False)
    fires: dict[Position, int] = field(default_factory=dict)
    victims: dict[Position, int] = field(default_factory=dict)
    hospital: Position = field(init=False)
    tick: int = 0
    _rng: random.Random = field(init=False)

    def __post_init__(self) -> None:
        # `__post_init__` roda logo após o `__init__` gerado pelo @dataclass.
        # Aqui montamos a grade, posicionamos o hospital e criamos o RNG.
        self.grid = Grid(self.config.grid_size)
        self.hospital = self.config.hospital_position
        self.grid.set(self.hospital, CellType.HOSPITAL)
        # Usar `random.Random` (instância) em vez do módulo global isola
        # esta simulação de outras chamadas aleatórias do programa.
        self._rng = random.Random(self.config.seed)

    # Conveniência
    @property
    def total_pending(self) -> int:
        """Quantos eventos (fogo + vítima) ainda estão ativos."""
        return len(self.fires) + len(self.victims)

    def is_fire(self, position: Position) -> bool:
        return position in self.fires

    def is_victim(self, position: Position) -> bool:
        return position in self.victims

    def is_hospital(self, position: Position) -> bool:
        return position == self.hospital

    # Atualização estocástica
    def update(self) -> None:
        """Avança um tick e gera eventos aleatórios respeitando os limites.

        Fluxo a cada chamada (executada no início de cada tick lógico):
            1. Incrementa o contador de ticks.
            2. Se o número atual de focos de fogo é menor que o máximo,
               sorteia um número em [0,1); se estiver abaixo da
               probabilidade de spawn, cria um novo foco.
            3. Mesma lógica para vítimas.
        """
        self.tick += 1
        if len(self.fires) < self.config.max_fires and self._rng.random() < self.config.fire_spawn_prob:
            self._spawn_event(CellType.FIRE)
        if len(self.victims) < self.config.max_victims and self._rng.random() < self.config.victim_spawn_prob:
            self._spawn_event(CellType.VICTIM)

    def _spawn_event(self, kind: CellType) -> None:
        """Tenta posicionar um novo evento em uma célula EMPTY aleatória.

        Até 20 tentativas — se em 20 sorteios não encontrar célula livre,
        desiste silenciosamente. Isso evita loop infinito quando o mapa
        está muito cheio.
        """
        for _ in range(20):  # tentativas até achar célula livre
            x = self._rng.randrange(self.grid.size)
            y = self._rng.randrange(self.grid.size)
            position = (x, y)
            # Só podemos "plantar" fogo/vítima em célula vazia —
            # evita sobrescrever hospital ou outro evento existente.
            if self.grid.get(position) is not CellType.EMPTY:
                continue
            self.grid.set(position, kind)
            # Registra também no dicionário dedicado, com o tick em que
            # o evento apareceu (útil para estatísticas futuras).
            if kind is CellType.FIRE:
                self.fires[position] = self.tick
            elif kind is CellType.VICTIM:
                self.victims[position] = self.tick
            return

    # Mutadores chamados pelos agentes
    def remove_fire(self, position: Position) -> bool:
        """Apaga um foco de fogo. Retorna True se de fato havia fogo ali.

        Chamado pelo bombeiro quando chega na célula-alvo.
        """
        if position in self.fires:
            del self.fires[position]
            self.grid.set(position, CellType.EMPTY)
            return True
        return False

    def pick_up_victim(self, position: Position) -> bool:
        """Retira uma vítima do mapa. Retorna True se havia vítima ali.

        Chamado pelo socorrista quando alcança a vítima. Depois disso, o
        socorrista ainda precisa caminhar até o hospital para concluir
        o resgate; essa etapa é responsabilidade do próprio agente.
        """
        if position in self.victims:
            del self.victims[position]
            self.grid.set(position, CellType.EMPTY)
            return True
        return False
