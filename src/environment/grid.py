"""Estrutura da grade n×n e divisão em quadrantes Q1..Q4.

Este módulo é o "tabuleiro" da simulação: uma matriz bidimensional onde
cada posição guarda um `CellType`. Toda movimentação, percepção e
busca de caminho dos agentes passa por aqui.

Pontos importantes para a apresentação:
    - A grade é sempre quadrada e de lado PAR, para poder ser dividida em
      quatro quadrantes iguais (Q1..Q4).
    - As coordenadas seguem a convenção (x, y) com origem no canto
      superior-esquerdo — mesma convenção usada pelo pygame.
    - A grade também oferece a noção de "vizinhança de 4" (norte, sul,
      leste, oeste), que é o que a busca em largura (BFS) consome.
"""

from __future__ import annotations

from typing import Iterable, Iterator

from .cell import CellType


# "Position" é apenas um apelido para tupla (x, y). Deixa as assinaturas
# de função mais legíveis sem criar uma classe nova.
Position = tuple[int, int]


class Grid:
    """Grade quadrada com células e suporte a quadrantes.

    Convenção de quadrantes (origem no canto superior-esquerdo):
        Q1 = superior-esquerdo
        Q2 = superior-direito
        Q3 = inferior-esquerdo
        Q4 = inferior-direito

    Analogia: imagine um tabuleiro de damas cortado em quatro retângulos
    iguais. Cada bombeiro cuida de um retângulo, e o BDI pode — em caso
    de emergência — pedir que um bombeiro cruze para outro.
    """

    def __init__(self, size: int) -> None:
        # Restrição de projeto: para dividir a grade em 4 quadrantes
        # exatamente iguais, o lado precisa ser par e razoavelmente grande.
        if size < 4 or size % 2 != 0:
            raise ValueError("Tamanho da grade deve ser par e >= 4 para divisão simétrica em quadrantes.")
        self.size = size
        # Matriz como lista-de-listas. Acessamos sempre via _cells[y][x]
        # para respeitar o fato de que "y é a linha, x é a coluna".
        self._cells: list[list[CellType]] = [
            [CellType.EMPTY for _ in range(size)] for _ in range(size)
        ]

    # Acessos básicos
    def in_bounds(self, position: Position) -> bool:
        """Verdadeiro se a posição (x, y) cai dentro da grade."""
        x, y = position
        return 0 <= x < self.size and 0 <= y < self.size

    def get(self, position: Position) -> CellType:
        """Lê o conteúdo de uma célula (supondo que está dentro dos limites)."""
        x, y = position
        return self._cells[y][x]

    def set(self, position: Position, cell: CellType) -> None:
        """Escreve um novo conteúdo em uma célula."""
        x, y = position
        self._cells[y][x] = cell

    # Quadrantes
    def quadrant_of(self, position: Position) -> int:
        """Retorna 1, 2, 3 ou 4 conforme a posição cai em cada quadrante.

        O mapa é dividido pela metade em ambos os eixos. O "meio" (half) é
        a coluna/linha central; quem está antes dela vai para Q1/Q3
        (esquerda) e quem está a partir dela vai para Q2/Q4 (direita).
        """
        x, y = position
        half = self.size // 2
        if x < half and y < half:
            return 1  # canto superior-esquerdo
        if x >= half and y < half:
            return 2  # canto superior-direito
        if x < half and y >= half:
            return 3  # canto inferior-esquerdo
        return 4      # canto inferior-direito

    def cells_in_quadrant(self, quadrant: int) -> Iterator[Position]:
        """Itera por todas as posições que pertencem a um dado quadrante.

        Útil para o drone patrulhar: ele só precisa se preocupar com o
        retângulo do próprio quadrante.
        """
        half = self.size // 2
        # Para Q1/Q3 as colunas vão de 0 até half (exclusivo);
        # para Q2/Q4 vão de half até o fim.
        x_range = range(0, half) if quadrant in (1, 3) else range(half, self.size)
        # Para Q1/Q2 as linhas ficam na metade de cima;
        # para Q3/Q4 na metade de baixo.
        y_range = range(0, half) if quadrant in (1, 2) else range(half, self.size)
        for y in y_range:
            for x in x_range:
                yield x, y

    def quadrant_bounds(self, quadrant: int) -> tuple[int, int, int, int]:
        """Retorna (x_min, y_min, x_max, y_max) inclusivos do quadrante.

        É a "caixa" do quadrante. Usado pelos bombeiros/drones para
        saberem se uma coordenada está no seu setor de atuação.
        """
        half = self.size // 2
        x_min = 0 if quadrant in (1, 3) else half
        x_max = (half - 1) if quadrant in (1, 3) else (self.size - 1)
        y_min = 0 if quadrant in (1, 2) else half
        y_max = (half - 1) if quadrant in (1, 2) else (self.size - 1)
        return x_min, y_min, x_max, y_max

    def quadrant_center(self, quadrant: int) -> Position:
        """Ponto central aproximado de um quadrante.

        Usado como "home" dos bombeiros: quando não têm tarefa, retornam
        para o centro do próprio quadrante para ficarem equidistantes de
        qualquer novo incêndio.
        """
        x_min, y_min, x_max, y_max = self.quadrant_bounds(quadrant)
        return (x_min + x_max) // 2, (y_min + y_max) // 2

    # Vizinhança
    @staticmethod
    def neighbors_4(position: Position) -> Iterable[Position]:
        """Gera as 4 posições adjacentes (norte, sul, leste, oeste).

        Chamamos de "von Neumann 4-vizinhança" (sem diagonais). Essa é a
        base da busca em largura (BFS) usada para planejar rotas.
        Não valida bordas — quem chama é responsável por filtrar.
        """
        x, y = position
        yield x + 1, y  # direita (leste)
        yield x - 1, y  # esquerda (oeste)
        yield x, y + 1  # abaixo (sul, pois y cresce para baixo)
        yield x, y - 1  # acima (norte)

    def passable_neighbors(self, position: Position) -> Iterator[Position]:
        """Vizinhos que estão dentro da grade E são transitáveis.

        É o filtro que a BFS e os agentes usam para decidir "para onde
        posso dar um passo". Exclui automaticamente: posições fora do
        mapa e células com fogo.
        """
        for nb in self.neighbors_4(position):
            if self.in_bounds(nb) and self.get(nb).is_passable():
                yield nb
