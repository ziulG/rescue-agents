"""Constantes globais da simulação.

Todos os "parâmetros afinados" do sistema vivem aqui em um único lugar.
Concentrar as constantes tem duas vantagens:
    - Facilita a apresentação: ao mostrar o comportamento em sala, basta
      ajustar um número (ex.: aumentar `fire_spawn_prob` para gerar mais
      incêndios) em vez de caçar o valor espalhado pelo código.
    - Reprodutibilidade: o `seed` fixo garante que a mesma simulação
      roda igual em cada execução, essencial para comparar duas
      estratégias de socorro de forma justa.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SimulationConfig:
    """Parâmetros imutáveis (`frozen=True`) da simulação.

    Dividido em blocos temáticos:
        Grade: dimensão e tamanho visual de cada célula.
        Janela: dimensões do HUD e moldura (espaço ao redor).
        Tempo: quanto tempo real dura cada tick lógico (ms).
        Eventos: probabilidades e limites de spawn de fogo/vítima.
        Hospital: posição relativa ao centro (offset).
        Drones: quantidade por quadrante.
        Semente: controla o gerador aleatório do `World`.
    """
    # Grade
    grid_size: int = 20   # Lado da grade em células (deve ser par).
    cell_px: int = 30     # Tamanho em pixels de cada célula ao desenhar.

    # Janela
    hud_width: int = 420  # Largura do painel lateral (HUD) em pixels.
    margin: int = 24      # Margem entre a grade, o HUD e a borda.
    fps: int = 60         # Quadros por segundo do loop visual.

    # Tempo de simulação: ms entre cada tick lógico
    # A animação roda a 60fps, mas a "lógica do mundo" só avança a cada
    # `tick_ms` milissegundos. Setas ↑/↓ ajustam entre min e max.
    tick_ms: int = 220
    min_tick_ms: int = 60
    max_tick_ms: int = 800
    tick_step_ms: int = 40

    # Eventos estocásticos (probabilidade por tick)
    # Ex.: fire_spawn_prob=0.06 significa 6% de chance de aparecer um
    # novo foco de incêndio a cada tick, desde que não tenhamos passado
    # de `max_fires` focos ativos.
    fire_spawn_prob: float = 0.06
    victim_spawn_prob: float = 0.05
    max_fires: int = 14
    max_victims: int = 18

    # Hospital fica no centro do mapa
    # Se quisermos deslocá-lo (ex.: 2 células à direita), basta alterar
    # este offset; o `World` usa `hospital_position` abaixo.
    hospital_offset: tuple[int, int] = (0, 0)

    # Quantidade de drones por quadrante (somente reativo simples)
    drones_per_quadrant: int = 1

    # Semente reprodutível (None = aleatório)
    # Com seed=7 temos uma corrida fixa e conhecida, boa para
    # demonstrar em sala.
    seed: int | None = 7

    # Altura mínima do painel HUD (caso o conteúdo precise de mais espaço que a grade).
    hud_min_height: int = 760

    @property
    def window_size(self) -> tuple[int, int]:
        """Calcula a dimensão total da janela pygame (grade + HUD + margens)."""
        grid_px = self.grid_size * self.cell_px
        width = grid_px + self.hud_width + self.margin * 3
        height = max(grid_px, self.hud_min_height) + self.margin * 2
        return width, height

    @property
    def hud_height(self) -> int:
        """Altura útil do HUD (limitada pela maior entre grade e mínimo)."""
        grid_px = self.grid_size * self.cell_px
        return max(grid_px, self.hud_min_height)

    @property
    def grid_origin(self) -> tuple[int, int]:
        """Canto superior-esquerdo da grade em pixels na janela."""
        return self.margin, self.margin

    @property
    def hud_origin(self) -> tuple[int, int]:
        """Canto superior-esquerdo do painel lateral."""
        return self.margin * 2 + self.grid_size * self.cell_px, self.margin

    @property
    def hospital_position(self) -> tuple[int, int]:
        """Posição absoluta do hospital no mapa (centro + offset)."""
        cx = self.grid_size // 2 + self.hospital_offset[0]
        cy = self.grid_size // 2 + self.hospital_offset[1]
        return cx, cy


# Instância singleton usada em todo o projeto. Importe `CONFIG` para
# consultar parâmetros sem precisar criar uma nova `SimulationConfig`.
CONFIG = SimulationConfig()
