# Sistema de Gestão de Emergências em uma Smart City

Simulação multiagente desenvolvida em Python + Pygame para a disciplina de
**Inteligência Artificial** (Universidade Federal do Maranhão —
Prof. Dr. Tiago Bonini Borchartt). Cinco arquiteturas de agentes colaboram
sob coordenação de um Comandante BDI para combater incêndios e resgatar
vítimas em uma cidade representada por uma grade `n × n` dividida em quatro
quadrantes.

![Prévia da simulação](src/util/preview.png)

---

## Sumário

- [Como executar](#como-executar)
- [Controles](#controles)
- [Mapeamento agentes ↔ aulas](#mapeamento-agentes--aulas)
- [Fluxo de mensagens](#fluxo-de-mensagens)
- [Arquitetura do código](#arquitetura-do-código)
- [Métricas: Objetivo vs Utilidade](#métricas-objetivo-vs-utilidade)
- [Decisões de projeto](#decisões-de-projeto)
- [Cobertura dos critérios do enunciado](#cobertura-dos-critérios-do-enunciado)

---

## Como executar

### Requisitos
- Python **3.10+** (testado em 3.14).
- macOS, Linux ou Windows.

### Instalação

```bash
cd t1-agents
python3 -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

> **Nota:** este projeto usa [`pygame-ce`](https://pyga.me/) (community
> edition) porque o `pygame` oficial ainda não publica wheels para Python
> 3.13/3.14. `pygame-ce` é um *drop-in replacement* totalmente compatível —
> o código importa `pygame` normalmente.

## Controles

| Tecla | Efeito |
|---|---|
| `Espaço` | Pausa / retoma a simulação |
| `↑` | Aumenta a velocidade da simulação |
| `↓` | Diminui a velocidade da simulação |
| `R` | Reinicia a simulação com estado limpo |
| `Esc` ou `Q` | Sai |

---

## Mapeamento agentes ↔ aulas

A tabela abaixo mostra a correspondência exata entre os cinco perfis
exigidos pelo enunciado, a arquitetura teórica correspondente (Aulas
03–04) e o arquivo de implementação.

| Perfil do enunciado | Arquitetura | Arquivo | Ideia-chave |
|---|---|---|---|
| **Drones de Vigilância** | Reativo Simples (Aula 03 §1) | `src/agents/drone.py` | Regra condição-ação pura; patrulhamento via função determinística da posição atual (sem memória). |
| **Bombeiros** (1 por quadrante) | Reativo Baseado em Modelos (Aula 03 §2) | `src/agents/firefighter.py` | Estado interno (quadrante, alvo, caminho). Só age sob despacho do BDI. Cruza quadrantes só com flag expressa. |
| **Socorrista Sequencial** | Baseado em Objetivos (Aula 03 §3) | `src/agents/goal_rescuer.py` | FIFO estrito. Persegue exatamente a ordem recebida, mesmo com vítima 2 vizinha. |
| **Socorrista Otimizador** | Baseado em Utilidade (Aula 03 §4) | `src/agents/utility_rescuer.py` | `U(v) = −manhattan(self, v)`. Recalcula argmax após cada salvamento. |
| **Comandante Central** | BDI — Beliefs/Desires/Intentions (Aula 04) | `src/agents/bdi_commander.py` | Implementa FRC, FGO, Filtro e Ação em funções nomeadas. Redireciona bombeiros entre quadrantes quando há múltiplos focos. |

---

## Fluxo de mensagens

Canal de comunicação central (`MessageBus`, pub/sub simples com caixa postal
por agente). Todas as mensagens são tipadas através do enum `MessageType`.

```
           ┌──────────────────────────────────────────┐
           │                                          │
  Drones ──┼──► FIRE_REPORT / VICTIM_REPORT ──► BDI ──┤
           │                                          │
           │      ┌────── FIGHT_FIRE ───────► Bombeiros (Q1..Q4)
           │      │                                   │
           │      └── RESCUE_LIST ── ► Goal │ Utility  │
  Agentes ─┼──► STATUS_UPDATE / TASK_DONE ──► BDI ────┘
           └──────────────────────────────────────────┘
```

- **Drones → BDI:** `FIRE_REPORT` e `VICTIM_REPORT` com coordenadas.
- **BDI → Bombeiros:** `FIGHT_FIRE` com `(coord, cross_quadrant)`.
- **BDI → Socorristas:** `RESCUE_LIST` com a lista de coordenadas.
- **Agentes → BDI:** `STATUS_UPDATE` (mudança de estado interno) e
  `TASK_DONE` (tarefa concluída, permite liberar a intenção).

---

## Arquitetura do código

```
t1-agents/
├── main.py                     # Entry point + loop principal (render 60 fps, tick lógico ~4 tps)
├── requirements.txt
├── preview.png
├── INSTRUCOES.md               # Enunciado original
├── AULAS.md                    # Resumo das aulas 01–06
└── src/
    ├── config.py               # SimulationConfig (tamanhos, taxas, sementes)
    ├── environment/
    │   ├── cell.py             # Enum CellType
    │   ├── grid.py             # Grade n×n, vizinhança, quadrantes
    │   └── world.py            # Estado global + spawn estocástico
    ├── messaging/
    │   ├── message.py          # Dataclass Message + MessageType
    │   └── message_bus.py      # Pub/sub com inboxes
    ├── pathfinding/
    │   └── bfs.py              # BFS (Aula 06) + manhattan
    ├── agents/
    │   ├── base_agent.py       # ABC: perceive → decide → act
    │   ├── drone.py
    │   ├── firefighter.py
    │   ├── goal_rescuer.py
    │   ├── utility_rescuer.py
    │   └── bdi_commander.py
    ├── metrics/
    │   └── performance.py      # Contadores de passos, distância, resgates
    └── ui/
        ├── theme.py            # Paleta + fontes
        ├── icons.py            # Ícones vetoriais (pygame.draw)
        ├── renderer.py         # Render da grade + agentes + rotas
        └── hud.py              # Painel lateral com BDI, agentes e métricas
```

### Ciclo de tick lógico (simplificado)

```python
world.update()          # spawn estocástico de fogo/vítimas
for drone in drones:    # reativo simples — só reporta
    drone.step()
bdi.step()              # FRC → FGO → Filtro → Ação
for ff in firefighters: # reativo com modelo — executa despachos
    ff.step()
goal_rescuer.step()     # baseado em objetivos
utility_rescuer.step()  # baseado em utilidade
metrics.update_derived(world.tick)
```

### BDI em detalhe

Cada ciclo do `BDICommander.step()` executa as quatro funções canônicas:

1. **`belief_revision`** — consome a caixa postal, atualiza `fires_known`,
   `victims_known`, `assigned_fires`, `assigned_victims`, `agent_status` e
   reconcilia com o estado real do mundo (eventos já resolvidos são
   descartados).
2. **`option_generation`** — separa os focos **sem despacho** e as vítimas
   **sem alocação**.
3. **`filter`** (deliberação) —
   - **Plano de Incêndio:** o foco do quadrante X é tratado pelo bombeiro
     desse quadrante. Se o quadrante tem ≥ 2 focos simultâneos, busca outro
     bombeiro ocioso e o envia com `cross_quadrant=True`.
   - **Plano de Resgate:** distribui as vítimas novas **alternadamente**
     entre Socorrista por Objetivos e por Utilidade. A alternância mantém
     a comparação justa entre as duas arquiteturas.
4. **`act`** — envia `FIGHT_FIRE` e `RESCUE_LIST` para concretizar as
   intenções geradas.

---

## Métricas: Objetivo vs Utilidade

Conforme exigido pelo enunciado, a simulação mede em tempo real:

| Métrica | Descrição |
|---|---|
| **Vítimas resgatadas** | Total entregue no hospital por cada socorrista. |
| **Passos na grade** | Número de células que o agente andou. |
| **Distância total** | Comprimento dos caminhos percorridos (custo acumulado). |
| **Esvaziou em** | Primeiro tick no qual a fila/pool do socorrista ficou vazia. |
| **Tempo/resgate** | Média de ticks por vítima entregue. |

O painel HUD exibe as duas arquiteturas **lado a lado**, em colunas com a
cor do respectivo agente no topo, facilitando a comparação.

Em execução típica (`seed = 7`, 200 ticks) o Socorrista por Utilidade
costuma consumir **menos passos** que o por Objetivos para o mesmo número
de resgates — exatamente o comportamento esperado do agente de utilidade
(Aula 03 §4), que escolhe a vítima mais próxima ao invés de seguir a fila
FIFO.

---

## Decisões de projeto

- **`pygame-ce` no lugar de `pygame`:** garante execução em Python 3.13+.
- **Ícones 100% vetoriais** (`pygame.draw`), evitando dependência de
  assets binários e facilitando escalonamento.
- **Drones sem memória:** a patrulha é uma função pura da posição atual
  (`f: (x, y, q) → próxima_célula`), permitindo manter fidelidade à
  restrição do enunciado ("não lembram onde já passaram") enquanto ainda
  cobrem o quadrante em serpentina.
- **BFS na grade:** custos uniformes (Aula 06) ⇒ BFS é completa e ótima.
  Usada por Bombeiros e ambos os Socorristas para planejar rotas.
- **Bombeiro só cruza quadrante com ordem expressa:** a flag
  `cross_quadrant` na mensagem `FIGHT_FIRE` modela a "ordem expressa" do
  enunciado. Sem ela, o bombeiro recusa a rota e volta para `IDLE`.
- **Alocação alternada de vítimas:** para tornar a comparação entre
  Objetivos e Utilidade justa (mesma quantidade total), o BDI divide as
  ocorrências na ordem em que chegam (um `RESCUE_LIST` para cada).
- **Reprodutibilidade:** `SimulationConfig.seed` fixa a aleatoriedade do
  mundo para facilitar a apresentação em sala.

---

## Cobertura dos critérios do enunciado

| Critério (enunciado) | Onde está coberto |
|---|---|
| Implementação correta das **5 arquiteturas** | `src/agents/*.py`, cada classe respeita as restrições do enunciado. |
| Fluxo correto de mensagens | `src/messaging/` + uso explícito nos `decide()` / `act()` de cada agente e no ciclo BDI. |
| **Medição de Desempenho** (Objetivo vs Utilidade) | `src/metrics/performance.py` + colunas comparativas no HUD (`src/ui/hud.py`). |
| Redirecionamento dinâmico dos bombeiros | `BDICommander.filter()` — regra de exceção para quadrantes com ≥ 2 focos. |
| Gerenciamento explícito de Desejos/Intenções | `BDICommander` implementa `belief_revision`, `option_generation`, `filter`, `act` como métodos nomeados. |

---

## Autoria

Trabalho desenvolvido para a disciplina de **Inteligência Artificial**
(UFMA / 2026.1, Prof. Dr. Tiago Bonini Borchartt).
