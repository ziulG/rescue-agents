# 🎓 Guia de Apresentação — Sistema de Gestão de Emergências em Smart City

Documento complementar ao `README.md`, feito para consulta rápida antes e
durante a apresentação ao professor. Foca no que eu preciso **dominar**:
a lógica dos agentes e os fluxos do sistema.

---

## 1. Visão geral em 1 parágrafo

Uma simulação multiagente que modela uma cidade em grade dividida em
quatro quadrantes. Cinco tipos de agentes cooperam para **apagar
incêndios** e **resgatar vítimas**: drones patrulham e reportam, um
Comandante BDI recebe os relatórios e despacha bombeiros (um por
quadrante, com redirecionamento dinâmico) e dois socorristas diferentes
(um FIFO, um otimizador) que disputam para mostrar qual arquitetura
gasta menos passos. O objetivo acadêmico é **comparar as arquiteturas
de agentes** (Aulas 03–04) em um mesmo cenário controlado.

---

## 2. Arquitetura geral (mapa de arquivos)

| Arquivo | Prioridade | Papel |
|---|---|---|
| `main.py` | Média | Loop pygame: eventos do teclado, timing, render. |
| `src/bootstrap.py` | **Alta** | `build_simulation` e `advance_tick` — o "ciclo de jogo". |
| `src/config.py` | Alta | Todos os parâmetros ajustáveis (grade, taxas, seed). |
| `src/environment/cell.py` | Alta | Enum `CellType` (EMPTY, FIRE, VICTIM, HOSPITAL). |
| `src/environment/grid.py` | Alta | Grade n×n, vizinhança 4, divisão em quadrantes. |
| `src/environment/world.py` | Alta | Estado dinâmico + spawn estocástico de eventos. |
| `src/messaging/message.py` | Alta | `Message` + enum `MessageType`. |
| `src/messaging/message_bus.py` | Alta | Pub/sub com caixa postal por agente. |
| `src/pathfinding/bfs.py` | Alta | Busca em largura (BFS) + `manhattan`. |
| `src/metrics/performance.py` | Alta | Contadores para o comparativo Goal vs Utility. |
| `src/agents/base_agent.py` | **Máxima** | ABC: `perceive → decide → act`. |
| `src/agents/drone.py` | **Máxima** | Reativo Simples: patrulha sem memória. |
| `src/agents/firefighter.py` | **Máxima** | Reativo c/ Modelo: estado interno + despacho BDI. |
| `src/agents/goal_rescuer.py` | **Máxima** | Baseado em Objetivos: FIFO estrito. |
| `src/agents/utility_rescuer.py` | **Máxima** | Baseado em Utilidade: `argmin(manhattan)`. |
| `src/agents/bdi_commander.py` | **MÁXIMA** | BDI: FRC → FGO → Filter → Act. **O coração do sistema.** |
| `src/ui/theme.py` | Baixa | Paleta de cores e fontes. |
| `src/ui/icons.py` | Baixa | Ícones 100% vetoriais. |
| `src/ui/renderer.py` | Baixa | Desenha grade, eventos, agentes, caminhos. |
| `src/ui/hud.py` | Baixa | Painel lateral (BDI, agentes, métricas). |

---

## 3. Mapa dos agentes (detalhado)

| Agente | Arquitetura | Atributos principais | Percepção | Regra de decisão (1 frase) | Interações (mensagens) | Condição de término do ciclo |
|---|---|---|---|---|---|---|
| **Drone** | Reativo Simples (Aula 03 §1) | `quadrant`, `position` (sem memória) | Célula atual + 4 vizinhas (raio 1) | "Se vejo fogo ou vítima, reporto; sempre ando o próximo passo da serpentina" | Envia: `FIRE_REPORT`, `VICTIM_REPORT` | Nunca para — patrulha infinitamente |
| **Firefighter** | Reativo com Modelo (Aula 03 §2) | `home_quadrant`, `target`, `path`, `cross_quadrant_allowed` | Inbox do BDI + estado da grade p/ BFS | "Se tenho despacho e caminho válido, ando; se cheguei, apago o fogo" | Recebe: `FIGHT_FIRE`. Envia: `STATUS_UPDATE`, `TASK_DONE`, `TASK_ABANDONED` | Volta a IDLE após apagar o fogo ou abandonar rota |
| **GoalRescuer** | Baseado em Objetivos (Aula 03 §3) | `queue` (deque FIFO), `target`, `carrying`, `path` | Inbox do BDI + posição da vítima/hospital | "Pega SEMPRE a primeira da fila, mesmo que distante" | Recebe: `RESCUE_LIST`. Envia: `STATUS_UPDATE`, `TASK_DONE` | IDLE quando a fila esvazia |
| **UtilityRescuer** | Baseado em Utilidade (Aula 03 §4) | `pool` (set), `target`, `carrying`, `path` | Inbox do BDI + posição de todas as vítimas conhecidas | "Escolhe a vítima com menor `manhattan` da posição atual" | Recebe: `RESCUE_LIST`. Envia: `STATUS_UPDATE`, `TASK_DONE` | IDLE quando o pool esvazia |
| **BDICommander** | BDI (Aula 04) | `fires_known`, `victims_known`, `assigned_fires`, `assigned_victims`, `busy_firefighters`, `abandoned_fires`, `_next_rescuer_is_goal` | Lê inbox central (relatórios + status) | Ver seção 4.5 abaixo (pseudocódigo completo) | Envia: `FIGHT_FIRE`, `RESCUE_LIST`. Recebe: tudo | Nunca para — orquestra sempre |

---

## 4. Fluxo de decisão por agente (pseudocódigo didático)

### 4.1 Drone (Reativo Simples)

```
a cada tick:
    avistamentos = []
    para cada célula em (posição_atual + 4 vizinhas):
        se célula == FIRE:
            avistamentos.append(FIRE_REPORT com coord)
        se célula == VICTIM:
            avistamentos.append(VICTIM_REPORT com coord)
    envia todos os avistamentos para o BDI
    posição = próximo_passo_serpentina(posição, quadrante)  // função pura
```

### 4.2 Firefighter (Reativo com Modelo)

```
a cada tick:
    para cada mensagem FIGHT_FIRE na inbox:
        alvo = payload.position
        cross_quadrant = payload.cross_quadrant
        planeja_rota_bfs(alvo)
        status = MOVING

    se não tem alvo: retorna IDLE

    se caminho ficou inválido:
        replaneja com BFS
        se BFS retornou vazio: TASK_ABANDONED (unreachable) e IDLE

    se posição == alvo:
        apaga o fogo; envia TASK_DONE; volta a IDLE

    senão:
        próximo = caminho[1]
        se próximo cruza fronteira E não tenho permissão:
            TASK_ABANDONED (cross_quadrant_denied); IDLE
        senão:
            move_to(próximo)
```

### 4.3 GoalRescuer (Baseado em Objetivos — FIFO)

```
a cada tick:
    para cada RESCUE_LIST na inbox:
        enfileira vítimas novas ao final da fila

    se sem alvo e sem carga e fila não-vazia:
        alvo = fila[0]   // FIFO ESTRITO — não olha distância
        planeja_rota_bfs(alvo)

    se posição == alvo:
        se não carregava:
            pega vítima; alvo = hospital; replanejamento
        senão:
            entrega (record_rescue); envia TASK_DONE
            se fila ainda tem gente: trava próxima
            senão: IDLE + record_empty

    senão:
        anda um passo do caminho
```

### 4.4 UtilityRescuer (Baseado em Utilidade — ÓTIMO local)

```
a cada tick:
    para cada RESCUE_LIST na inbox:
        adiciona vítimas ao pool (set)

    sanitiza pool: remove vítimas que não existem mais no mundo

    se sem alvo e sem carga e pool não-vazio:
        // ARGMAX da utilidade U(v) = -manhattan(self, v)
        alvo = argmin(v em pool: manhattan(self.posição, v))
        planeja_rota_bfs(alvo)

    resto igual ao GoalRescuer, mas com pool (set) no lugar da fila.
    Após entregar no hospital, recalcula o argmax novamente (o melhor
    alvo muda porque a posição atual mudou).
```

### 4.5 BDICommander (Beliefs / Desires / Intentions)

```
a cada tick:
    msgs = inbox()

    // ======== FRC: Revisão de Crenças ========
    para cada msg em msgs:
        se FIRE_REPORT e fogo realmente existe e ainda não conhecido:
            fires_known[pos] = tick
        se VICTIM_REPORT idem → victims_known
        se STATUS_UPDATE de bombeiro voltando a IDLE:
            busy_firefighters.discard(sender)
        se TASK_DONE (fire|rescue):
            limpa fires_known/victims_known e as intenções correspondentes
        se TASK_ABANDONED (fire):
            assigned_fires.pop(pos); abandoned_fires.add(pos)
            busy_firefighters.discard(sender)

    reconcilia crenças com o mundo (descarta eventos que não existem mais)

    // ======== FGO: Geração de Opções ========
    unassigned_fires    = fires_known    \ assigned_fires
    unassigned_victims  = victims_known  \ assigned_victims

    // ======== FILTER: Deliberação → Intenções ========
    para cada quadrante q com focos não-atribuídos:
        home_ff = bombeiro do quadrante q
        primeiro_foco = lista[0]
        se home_ff está livre:
            cross = (primeiro_foco in abandoned_fires)  // só autoriza se já abandonou antes
            emite FireIntention(primeiro_foco, home_ff, cross)
        para os focos extras (≥ 2º do mesmo quadrante):
            helper = qualquer bombeiro OCIOSO de outro quadrante
            se helper existe:
                emite FireIntention(foco, helper, cross_quadrant=True)

    para cada vítima_nova em unassigned_victims:
        se _next_rescuer_is_goal: → GoalRescuer
        senão:                    → UtilityRescuer
        _next_rescuer_is_goal = not _next_rescuer_is_goal   // alterna

    // ======== ACT: Envia as Mensagens ========
    envia FIGHT_FIRE para cada fire_intention
    envia RESCUE_LIST (agregado) para cada rescuer
```

---

## 5. Fluxo de execução do programa

```
python main.py
    ↓
main.run()
    ↓
pygame.init() + janela + renderer + hud
    ↓
state = initialize_state(CONFIG)        // bootstrap.py
    ↓
build_simulation:
    World(config)  →  MessageBus  →  PerformanceTracker
    4×Drone  (1 por quadrante, canto superior-esquerdo)
    4×Firefighter (1 por quadrante, centro do quadrante)
    GoalRescuer (@hospital)
    UtilityRescuer (@hospital)
    BDICommander (recebe FirefighterRecord[])
    ↓
loop:
    dt = clock.tick(60)              // 60 fps
    processa eventos (teclado)
    se não pausado:
        tick_accumulator += dt
        while tick_accumulator >= tick_ms:
            advance_tick(state)      // UM tick lógico
    render(surface, renderer, hud, state)
    pygame.display.flip()
```

Dentro de `advance_tick` (ordem fixa):

```
world.update()                  // sorteia novos fogos/vítimas
for drone in drones: drone.step()   // reportam FIRE/VICTIM_REPORT
bdi.step()                          // FRC → FGO → Filter → Act
for ff in firefighters: ff.step()   // consomem FIGHT_FIRE, andam ou apagam
goal_rescuer.step()                 // consome RESCUE_LIST, anda/pega/entrega
utility_rescuer.step()              // idem, com argmax de utilidade
metrics.update_derived(world.tick)  // tempo médio por resgate
```

---

## 6. Fluxo de mensagens consolidado

```
           ┌──────────────────────────────────────────┐
           │                                          │
  Drones ──┼──► FIRE_REPORT / VICTIM_REPORT ──► BDI ──┤
           │                                          │
           │      ┌────── FIGHT_FIRE ───────► Bombeiros (Q1..Q4)
           │      │    (position, cross_quadrant)     │
           │      └── RESCUE_LIST ────────► Goal │ Utility  │
  Agentes ─┼──► STATUS_UPDATE / TASK_DONE ──► BDI ────┘
           │         / TASK_ABANDONED                 │
           └──────────────────────────────────────────┘
```

Quando cada tipo é disparado:

| Mensagem | Remetente | Destinatário | Momento |
|---|---|---|---|
| FIRE_REPORT | Drone | BDI | Drone vê fogo no seu raio de visão |
| VICTIM_REPORT | Drone | BDI | Drone vê vítima |
| FIGHT_FIRE | BDI | Bombeiro X | Filter decidiu quem cuida do foco |
| RESCUE_LIST | BDI | Goal/Utility | Nova(s) vítima(s) atribuída(s) |
| STATUS_UPDATE | Qualquer | BDI | Mudança de estado interno |
| TASK_DONE | Executor | BDI | Fogo apagado OU vítima entregue |
| TASK_ABANDONED | Bombeiro | BDI | Rota inviável ou fronteira bloqueada |

---

## 7. Glossário rápido (termos que o professor pode perguntar)

- **BDI** (Beliefs/Desires/Intentions): arquitetura em que o agente
  mantém explicitamente suas crenças, seus desejos e os planos que se
  comprometeu a executar.
- **FRC** (Função de Revisão de Crenças): primeiro passo do ciclo BDI;
  processa percepções/mensagens e atualiza os "beliefs".
- **FGO** (Função de Geração de Opções): gera candidatos a novas
  intenções (o que poderíamos fazer agora?).
- **Filter** (deliberação): aplica regras e prioridades para escolher,
  entre as opções, quais viram intenções de fato.
- **BFS** (Breadth-First Search / busca em largura): algoritmo que acha
  o caminho mais curto em grafos com custos iguais. Como a nossa grade
  tem custo 1 por movimento, BFS é completa e ótima (Aula 06).
- **Manhattan**: distância de "táxi" = |dx| + |dy|. Heurística barata
  para estimar "quão perto" duas células estão.
- **FIFO** (First-In, First-Out): política de fila onde o primeiro a
  entrar é o primeiro a sair. Usada pelo Goal Rescuer.
- **argmax / argmin**: valor do argumento que maximiza/minimiza a
  função. `argmin(v in pool: manhattan(self, v))` = a vítima mais
  próxima.
- **Reativo Simples**: agente que só reage ao estímulo presente, sem
  memória nem plano. Exemplo clássico: termostato.
- **Reativo Baseado em Modelos**: tem um modelo interno do mundo (ex:
  "estou a caminho do foco F com rota R"), mas reage principalmente a
  estímulos.
- **Baseado em Objetivos**: tem um objetivo explícito e planeja ações
  para alcançá-lo.
- **Baseado em Utilidade**: atribui valor numérico a cada opção e
  escolhe a de maior utilidade — otimizador.
- **Função de utilidade** `U(v)`: fórmula que mapeia uma opção `v` em
  um número. Aqui, `U(v) = −manhattan(self, v)`.
- **Quadrante**: cada um dos 4 retângulos iguais em que o mapa é
  dividido (Q1=sup.-esq., Q2=sup.-dir., Q3=inf.-esq., Q4=inf.-dir.).
- **cross_quadrant**: flag na mensagem FIGHT_FIRE que autoriza o
  bombeiro a cruzar a fronteira do seu quadrante.

---

## 8. Possíveis perguntas do professor — respostas prontas

**"Por que o drone não tem memória?"**
> Porque o enunciado pede explicitamente um agente reativo simples
> puro (Aula 03 §1). Nossa implementação deixa isso auto-evidente: o
> próximo passo é uma função matemática da posição atual e do
> quadrante — `next = f(pos, q)`. Se eu teleportar o drone, ele
> continua a serpentina corretamente, provando que não depende de
> histórico.

**"Por que BFS e não A\*?"**
> Na nossa grade todos os movimentos custam 1. Com custos uniformes,
> BFS já é **completa** e **ótima**. A\* só ganharia performance se
> tivéssemos heurística útil, e mesmo assim não melhoraria a qualidade
> do caminho. Em grade pequena a diferença de tempo é desprezível.

**"Qual a diferença essencial entre o Goal e o Utility Rescuer?"**
> Estrutura de dados e critério de escolha. O Goal usa `deque` (fila
> FIFO) e atende SEMPRE a primeira da lista, ignorando distância. O
> Utility usa `set` e recalcula, em cada parada, o argmax da utilidade
> U(v) = −manhattan(posição, v). Em execuções típicas com seed=7, o
> Utility gasta MENOS passos para o mesmo número de resgates — exatamente
> o comportamento esperado da Aula 03 §4.

**"Por que alocar vítimas alternadamente?"**
> Para a comparação ser justa. Se o BDI mandasse todas as vítimas para
> um único socorrista, o outro ficaria ocioso. Alternando, ambos
> recebem a mesma quantidade de tarefas, em ordem idêntica de chegada
> — as métricas no HUD medem de fato as duas arquiteturas, não o
> volume de trabalho.

**"Quando um bombeiro cruza quadrantes?"**
> Só quando o BDI envia FIGHT_FIRE com `cross_quadrant=True`. Isso
> acontece em dois casos: (a) um quadrante tem ≥ 2 focos simultâneos e
> o BDI recruta um bombeiro ocioso de outro quadrante; (b) o foco foi
> previamente abandonado (o bombeiro tentou, mas a rota exigia
> atravessar fronteira) e o BDI reatribui autorizando o desvio — essa
> permissão é o que evita o laço "abandono → reatribuição → abandono"
> que o `abandoned_fires` controla.

**"Como o BDI evita atribuir o mesmo fogo duas vezes?"**
> Pelo dicionário `assigned_fires`: assim que uma intenção é emitida,
> a coordenada entra nele. No próximo FGO, esse foco já não aparece na
> lista de "não-atribuídos". Só é removido quando chega TASK_DONE ou
> TASK_ABANDONED.

**"O BDI é um agente?"**
> Sim, mas sem corpo físico. Ele não herda de `BaseAgent` porque não
> tem posição, não anda, não apaga fogo. É um "agente administrativo"
> que existe somente no barramento de mensagens.

**"Como funciona o spawn dos eventos?"**
> A cada tick, `World.update` incrementa o contador e, se o limite
> máximo não foi atingido, sorteia dois números em [0,1). Se abaixo
> das probabilidades configuradas (`fire_spawn_prob`,
> `victim_spawn_prob`), escolhe uma célula aleatória EMPTY e planta o
> evento. Usa uma semente fixa (seed=7) para a demonstração ser
> reprodutível.

**"Por que o BDI depende de `abandoned_fires`?"**
> Sem esse conjunto, o bombeiro que abandona por "cross_quadrant
> denied" devolveria a missão e o BDI reatribuiria SEM autorização →
> abandono de novo → loop infinito. Ao registrar o foco como
> abandonado, o BDI autoriza `cross_quadrant=True` na próxima
> tentativa, quebrando o ciclo.

---

## 9. Checklist pessoal antes de apresentar

- [ ] Executei `python main.py` e rodei por uns 30 segundos sem erros?
- [ ] Sei mostrar no código onde estão FRC, FGO, Filter e Act do BDI?
  (→ `src/agents/bdi_commander.py`, métodos `belief_revision`,
  `option_generation`, `filter`, `act`)
- [ ] Consigo explicar a função de utilidade do `UtilityRescuer` em
  1 frase?
- [ ] Consigo explicar em que situação o bombeiro cruza fronteira?
- [ ] Li as métricas no HUD e sei comentar qual socorrista está à frente?
- [ ] Tenho uma resposta pronta para "por que alocação alternada"?

---

Boa apresentação! 🎤
