"""Tipos possíveis de conteúdo de uma célula da grade.

Este módulo define o "alfabeto" do mundo: cada célula do mapa é um único
valor desta enumeração. É a menor peça do projeto, mas toda a simulação
depende dela — agentes decidem com base no que enxergam em cada célula,
e o renderizador desenha cores/ícones a partir deste tipo.

Analogia: pense neste arquivo como a "legenda de um tabuleiro de jogo" —
ela diz quais peças existem (vazia, fogo, vítima, hospital) antes de
qualquer regra ser aplicada.
"""

from __future__ import annotations

from enum import Enum, auto


class CellType(Enum):
    """Conteúdo possível de uma célula da grade.

    Usamos `auto()` para deixar o Python atribuir inteiros únicos — o valor
    exato não importa; o que importa é a identidade do nome. Comparações
    devem sempre usar `is` (ex: `cell is CellType.FIRE`) e nunca `==` com
    números.
    """

    EMPTY = auto()      # Célula livre: qualquer agente pode passar por cima.
    FIRE = auto()       # Foco de incêndio: bloqueia passagem comum; alvo do bombeiro.
    VICTIM = auto()     # Vítima aguardando resgate: alvo dos socorristas.
    HOSPITAL = auto()   # Célula fixa (centro do mapa) para onde as vítimas são levadas.

    def is_passable(self) -> bool:
        """Define se um agente pode pisar na célula sem efeitos colaterais.

        Regra de negócio:
            - FOGO é a única célula intransitável "por padrão".
            - O HOSPITAL é transitável porque é o destino dos socorristas
              quando carregam uma vítima.
            - VÍTIMA também é transitável: o socorrista precisa entrar na
              célula para "pegá-la".
        """
        # Hospital é alvo de entrega e é livre para passar; fogo bloqueia movimentação.
        return self is not CellType.FIRE
