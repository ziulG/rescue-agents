"""Busca em largura (Aula 06) e utilidades de distância para a grade.

Este módulo fornece duas ferramentas que os agentes usam o tempo inteiro:
    1) `manhattan(a, b)`: distância "de táxi" entre duas células, ou seja,
       |dx| + |dy|. É uma estimativa barata de quão longe um ponto está
       do outro, usada pelo socorrista de utilidade para decidir qual
       vítima é "mais próxima".
    2) `bfs(start, goal, grid)`: encontra o caminho MAIS CURTO entre duas
       células, evitando obstáculos. Usa *Breadth-First Search* (BFS),
       que em português chamamos de "busca em largura".

Por que BFS em vez de A* ou Dijkstra? Na nossa grade, todos os passos
custam 1 (um movimento vertical ou horizontal). Com custos uniformes,
BFS é garantidamente **completa** (se existir caminho, ela acha) e
**ótima** (o primeiro caminho encontrado é o de menor custo). Em uma
grade pequena como esta, não há ganho prático em usar algoritmos
mais sofisticados.

Intuição da BFS: imagine jogar uma pedra na água a partir da célula
inicial. As ondas se espalham em círculos concêntricos. Quando a onda
alcança o destino, você sabe que chegou pelo caminho mais curto, pois
qualquer rota por círculos mais internos seria mais longa.
"""

from __future__ import annotations

from collections import deque
from typing import Callable

from ..environment.grid import Grid, Position


def manhattan(a: Position, b: Position) -> int:
    """Distância de Manhattan (ou "distância de táxi") entre dois pontos.

    Recebe o nome porque, em uma cidade em grade como Manhattan, você só
    pode andar nas ruas (nunca em diagonal). A distância real percorrida
    é a soma das diferenças absolutas em cada eixo.
    """
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# Nó de caminho: (posição, posição_anterior). Usado internamente pelo
# dicionário `came_from` que reconstrói o caminho após a busca.
PathNode = tuple[Position, Position | None]


def bfs(
    start: Position,
    goal: Position,
    grid: Grid,
    *,
    is_blocked: Callable[[Position], bool] | None = None,
    allow_goal_block: bool = True,
) -> list[Position]:
    """Retorna o caminho mais curto entre `start` e `goal` usando BFS.

    A grade tem custo uniforme; portanto BFS é completa e ótima (Aula 06).
    Mantemos o conjunto `closed` para evitar reexpansões.
    `allow_goal_block` permite alcançar o destino mesmo se ele for "bloqueado"
    (ex.: célula com fogo é bloqueada para passagem, mas é o alvo do bombeiro).

    Parâmetros:
        start: célula de partida.
        goal: célula de destino.
        grid: a grade onde a busca acontece (usada para vizinhança e limites).
        is_blocked: função opcional que diz se uma célula é intransitável.
                    Se não fornecida, usamos a regra padrão do `CellType`
                    (qualquer coisa que não seja passável conta como bloqueio).
        allow_goal_block: se True, o destino pode ser uma célula bloqueada.
                          Isto é essencial para o bombeiro, cujo alvo É o fogo
                          (uma célula bloqueada por definição).

    Retorno:
        Lista de posições do `start` até o `goal` (inclusivos), ou lista
        vazia se não houver caminho.
    """

    # Caso trivial: já estamos no destino.
    if start == goal:
        return [start]

    # Se o chamador não forneceu critério de bloqueio, usa o padrão:
    # "a célula não é passável".
    is_blocked = is_blocked or (lambda pos: not grid.get(pos).is_passable())

    # `frontier` é a fila das células que ainda precisam ser exploradas.
    # `deque` é usada porque suporta remoção pela esquerda em O(1).
    frontier: deque[Position] = deque([start])
    # `came_from` mapeia cada posição visitada para "de onde viemos".
    # Permite reconstruir o caminho no final, andando para trás até `start`.
    came_from: dict[Position, Position | None] = {start: None}

    while frontier:
        # BFS clássica: sempre retira o mais antigo da fila (FIFO).
        current = frontier.popleft()
        for nb in grid.neighbors_4(current):
            # Três filtros para ignorar o vizinho:
            # 1) fora do mapa OU já visitado;
            if not grid.in_bounds(nb) or nb in came_from:
                continue
            # 2) bloqueado (só barramos se NÃO for o destino);
            if nb != goal and is_blocked(nb):
                continue
            # 3) destino bloqueado mas não permitimos pousar em bloqueio.
            if nb == goal and is_blocked(nb) and not allow_goal_block:
                continue
            # Marca a origem e empurra para a fila.
            came_from[nb] = current
            # Se for o destino, já podemos reconstruir e terminar.
            if nb == goal:
                return _reconstruct(came_from, goal)
            frontier.append(nb)

    # Fila esvaziou sem encontrar o destino → não existe caminho.
    return []


def _reconstruct(came_from: dict[Position, Position | None], goal: Position) -> list[Position]:
    """Reconstrói o caminho andando de trás para frente, do `goal` até `start`.

    No final invertemos a lista para que o resultado fique na ordem natural
    (start → ... → goal).
    """
    path: list[Position] = []
    current: Position | None = goal
    while current is not None:
        path.append(current)
        current = came_from[current]
    path.reverse()
    return path
