# Aulas — Inteligência Artificial (P1)

> **Contexto consolidado para o trabalho `t1-agents` (Sistema de Gestão de Emergências em uma Smart City).**
> Resumo estruturado das Aulas 1–6 do Prof. Dr. Tiago Bonini Borchartt (UFMA).
> Foco: conceitos teóricos necessários para implementar os 5 perfis de agente exigidos pelo trabalho — Reativo Simples (Drones), Reativo Baseado em Modelo (Bombeiros), Baseado em Objetivos (Socorrista Sequencial), Baseado em Utilidade (Socorrista Otimizador) e BDI (Comandante Central).

## Sumário

- [Aula 01 — Apresentação da Disciplina e Panorama de IA](#aula-01--apresentação-da-disciplina-e-panorama-de-ia)
- [Aula 02 — Introdução à IA: Abordagens, Turing, História](#aula-02--introdução-à-ia-abordagens-turing-história)
- [Aula 03 — Agentes Inteligentes (núcleo teórico do trabalho)](#aula-03--agentes-inteligentes-núcleo-teórico-do-trabalho)
- [Aula 04 — Programação Orientada a Agentes e Arquitetura BDI](#aula-04--programação-orientada-a-agentes-e-arquitetura-bdi)
- [Aula 05 — Estratégias de Busca: Formulação de Problemas](#aula-05--estratégias-de-busca-formulação-de-problemas)
- [Aula 06 — Estratégias de Busca II: Busca Cega](#aula-06--estratégias-de-busca-ii-busca-cega)
- [Mapeamento Aulas → Trabalho t1-agents](#mapeamento-aulas--trabalho-t1-agents)

---

## Aula 01 — Apresentação da Disciplina e Panorama de IA

### Objetivos da disciplina
- Apresentar conceitos básicos de IA.
- Introduzir diferentes técnicas e aplicações.

### Ementa (visão geral)
1. **Introdução** — definições, histórico, abordagens, agentes racionais.
2. **Agentes Inteligentes** — definições, arquitetura genérica, interação ambiente-agente, autonomia, tipos de agentes (reflexivos, orientados a objetivos, utilitários), tipos de ambientes.
3. **Estratégias de busca** — formulação, busca de soluções, representação de conhecimento (regras de produção, frames, redes semânticas, lógica de 1ª ordem, programação em lógica).
4. **Planejamento** — agente planejador, planejamento de ordem parcial.
5. **Aprendizado de máquina** — indutivo, árvores de decisão, redes neurais, programação genética.
6. **Processamento de linguagem natural** — análise lexical/sintática/semântica, agentes cooperativos.

### Definições de IA citadas
- **John McCarthy (1956):** "ciência e engenharia de produzir máquinas inteligentes".
- **Russell & Norvig (1993):** "estudo e implementação de **agentes racionais**". ← linha adotada na disciplina.
- **Schutzer (1987):** sistema de IA não só armazena/manipula dados, mas **adquire, representa e manipula conhecimento**, podendo deduzir/inferir novos conhecimentos.

### O que será explorado na disciplina
- Programação de Agentes Inteligentes: **Reativos, Deliberativos, Orientados por Objetivos, Cooperativos**.
- Algoritmos de busca: **Heurística, Local, Cega, Genético, MinMax**.
- Lógica: Proposicional, 1ª Ordem, Inferência, Programação Lógica.
- Aprendizado: Supervisionado, Não-Supervisionado, Por Reforço.

### Bibliografia
- **Básica:** Russell, S. & Norvig, P. *Artificial Intelligence: A Modern Approach*, Prentice Hall, 1995.
- **Complementar:** Rich, E. *Artificial Intelligence*, McGraw-Hill, 1993; Winston, P. H. *Artificial Intelligence*, Addison-Wesley, 1992.

---

## Aula 02 — Introdução à IA: Abordagens, Turing, História

### As quatro abordagens da IA

| Pensam como humanos | Pensam racionalmente |
|---|---|
| General Problem Solver, IBM Watson | Lógica, silogismo |
| **Agem como humanos** | **Agem racionalmente** |
| PLN, Aprendizado de Máquina, Visão Computacional | **Agentes**, Robótica, Controles autônomos |

> A disciplina (e o trabalho) adota a vertente **agem racionalmente** ⇒ **agentes**.

### Teste de Turing
- Proposto em 1950: "Uma máquina pode pensar?"
- A máquina passa se um interrogador humano não consegue, por escrito, distinguir respostas humanas de respostas da máquina.
- Capacidades exigidas:
  - Processamento de linguagem natural (comunicação).
  - Representação de conhecimento.
  - Raciocínio automatizado.
  - Aprendizado de máquina.
- **Teste de Turing Total** acrescenta: visão computacional, robótica, aparência.

### Linhas filosóficas relevantes
- **Dualismo** (Descartes), **Materialismo** (Leibniz), **Empirismo** (Locke), **Indução** (princípio lógico).

### Algoritmo de Aristóteles
> "Não deliberamos sobre os fins, mas sobre os meios… procuramos saber como alcançá-los pelo caminho mais fácil e eficaz; se chegarmos a uma impossibilidade, abandonamos a busca."

Inspiração filosófica para o **General Problem Solver (GPS)** — primeiro solucionador genérico, mas vítima de explosão combinatória.

### Disciplinas que alimentam a IA
Filosofia, Matemática (lógica/computação/probabilidade), Psicologia, Economia (Teoria dos Jogos), Neurociência, Linguística, Engenharia, Ciência da Computação, Biologia, Física.

### Marcos históricos
- **1943** — McCulloch & Pitts: neurônio artificial.
- **1949** — Aprendizagem de Hebb.
- **1950** — Turing publica *Computing Machinery and Intelligence*.
- **1951** — SNARC (Minsky & Edmonds): primeiro computador de rede neural.
- **1966–73** — Crise: limitações sintáticas, explosão combinatória.
- **1980** — IA como indústria.
- **1986** — Retorno das redes neurais (backpropagation).
- **1987** — IA torna-se ciência.
- **1995** — Surgem os **agentes inteligentes** (núcleo da disciplina).

### Problemas e soluções atuais
- Inferência sob incerteza, aprendizado, classificação, predição, percepção, escolha, comunicação, **competir e cooperar com outros seres inteligentes** (multi-agente).
- Soluções: busca, algoritmos genéticos, Markov, teoria dos jogos, árvores de decisão, redes neurais, RL, visão, **sistemas multiagentes**, robótica.

### Gartner Hype Cycle (5 estágios)
1. Disparador de inovação.
2. Pico de expectativas infladas.
3. Curva da desilusão.
4. Ladeira do esclarecimento.
5. Planalto de produtividade.

### Leis de Asimov
- **1ª:** Não ferir humano nem permitir, por inação, que sofra.
- **2ª:** Obedecer ordens humanas, exceto se contrariar a 1ª.
- **3ª:** Proteger sua existência, exceto se contrariar 1ª ou 2ª.
- **Lei Zero:** Não causar mal à humanidade.

---

## Aula 03 — Agentes Inteligentes (núcleo teórico do trabalho)

> **Esta é a aula central para o trabalho.** Define o que é um agente, racionalidade, PEAS, ambientes e os 4 tipos básicos de agente que correspondem (com BDI da Aula 04) aos 5 perfis exigidos.

### Definição de agente
> Um agente é algo capaz de **perceber** seu ambiente por meio de **sensores** e de **agir** sobre ele por meio de **atuadores**.

### Exemplos
- **Humano:** olhos/ouvidos → mãos/pernas.
- **Robótico:** câmeras/IR → motores.
- **Software:** teclado/arquivos/pacotes de rede → tela/disco/pacotes de saída.

### Mapeando percepções em ações
- **Sequência de percepções** = histórico completo do que o agente percebeu.
- **Função do agente:** `f: P* → A` (P* = sequência de percepções, A = ação).
- O **programa** roda em uma **arquitetura física** para produzir `f`.
- **Agente = arquitetura + programa.**

### Exemplo canônico: aspirador de pó
- Percepções: `[posição, conteúdo]`, ex.: `[A, sujo]`.
- Ações: `Esquerda`, `Direita`, `Aspirar`, `NoOp`.
- Programa: *"se o quadrado atual estiver sujo, aspirar; senão mover para o outro lado."*

### Agente Racional
> Para cada sequência de percepções possíveis, o agente racional **seleciona a ação que se espera maximizar sua medida de desempenho**, dada a evidência das percepções e qualquer conhecimento interno.

- **Racionalidade ≠ perfeição.** Racionalidade maximiza o **desempenho esperado**; perfeição maximiza o **real**.
- A escolha racional só depende das percepções **até o momento**.
- Agentes podem (e devem) executar **ações de coleta de informação** (exploração).
- Podem **aprender** ⇒ tornam-se **autônomos**.

### Modelo PEAS (passo 1 do projeto de qualquer agente)
- **P**erformance — medida de desempenho.
- **E**nvironment — ambiente.
- **A**ctuators — atuadores.
- **S**ensors — sensores.

#### Exemplos de PEAS
| Cenário | Performance | Environment | Actuators | Sensors |
|---|---|---|---|---|
| Motorista Uber | Viagem segura/rápida, sem multas, conforto, lucro | Ruas, veículos, pedestres, clientes | Direção, acelerador, freio, embreagem, marcha, seta, buzina | Câmera, sonar, velocímetro, GPS, hodômetro, acelerômetro, microfone |
| Diagnóstico médico | Paciente saudável, mín. custos/processos | Paciente, hospital, equipe | Tela: perguntas, testes, diagnósticos | Teclado: sintomas, respostas |
| Robô separador | % peças em bandejas certas | Correia + bandejas | Braço/mão articulados | Câmera, sensores angulares |
| Instrutor de inglês | Maximizar nota do aluno | Conjunto de alunos | Exibir exercícios, sugestões | Teclado |

> **Aplicar PEAS ao trabalho t1-agents:** ver a [seção final](#mapeamento-aulas--trabalho-t1-agents).

### Propriedades dos ambientes de tarefa

| Propriedade | Descrição |
|---|---|
| **Completamente observável** vs **parcialmente observável** | Sensores dão acesso ao estado completo do ambiente em cada instante? |
| **Determinístico** vs **estocástico** | Próximo estado é totalmente determinado pelo estado atual + ação? Se for determinístico exceto pela ação de outros agentes ⇒ **estratégico**. |
| **Episódico** vs **sequencial** | A escolha de cada ação depende só do episódio atual? |
| **Estático** vs **dinâmico** | Ambiente muda enquanto o agente delibera? Se não muda mas o desempenho cai com o tempo ⇒ **semidinâmico**. |
| **Discreto** vs **contínuo** | Número limitado e bem definido de percepções/ações? |
| **Agente único** vs **multi-agente** | Sozinho ou com outros? Multi pode ser **cooperativo** ou **competitivo**. |

#### Exemplo comparativo
| Propriedade | Xadrez c/ relógio | Xadrez s/ relógio | Direção Uber |
|---|---|---|---|
| Completamente observável | Sim | Sim | Não |
| Determinístico | Sim | Sim | Não |
| Episódico | Não | Não | Não |
| Estático | Semi | Sim | Não |
| Discreto | Sim | Sim | Não |
| Agente único | Não | Não | Não |

> O mundo real é **parcialmente observável, estocástico, sequencial, dinâmico, contínuo, multi-agente**.

### Programas e funções de agentes
- O agente é completamente especificado pela função que mapeia percepções em ações.
- Objetivo: representar essa função racional **concisamente**.

### Agente dirigido por tabela (anti-padrão)
```
Função AGENTE-DIRIGIDO-POR-TABELA(percepção) retorna ação
    estáticas:
        percepções (sequência, vazia)
        tabela (ações indexadas por sequências de percepções)
    anexar percepção ao fim de percepções
    ação ← ACESSAR(percepções, tabela)
    retornar ação
```
Desvantagens: tabela gigante (xadrez = 10¹⁵⁰ entradas), tempo para construir, sem autonomia, aprendizado lento.

### Os 4 tipos básicos de agentes (do mais simples ao mais geral)

#### 1. Agente Reativo Simples
- Decide com base **apenas na percepção atual**.
- **Regras condição-ação** (`se-então`) ligam percepção → ação diretamente.
- **Funciona apenas se** o ambiente é **completamente observável** e a decisão pode sair só da percepção atual.
- Pseudocódigo (aspirador):
```
Função AGENTE-ASPIRADOR-REATIVO([posição, estado]) retorna ação
    se estado = Sujo então retorna Aspirar
    senão se posição = A então retorna Direita
    senão se posição = B então retorna Esquerda
```
> **Mapeamento direto:** os **Drones de Vigilância** do trabalho t1-agents são deste tipo.

#### 2. Agente Reativo Baseado em Modelos
- Mantém **estado interno** que descreve o que o agente acredita sobre o mundo (modelo).
- Atualiza o estado com base na ação anterior + percepção atual.
- Usa regras condição-ação sobre esse estado.
- Pseudocódigo:
```
Função AGENTE-REATIVO-COM-ESTADOS(percepção) retorna ação
    estáticas:
        estado (descrição do estado atual do mundo)
        regras (conjunto de regras condição-ação)
        ação (a ação mais recente, inicialmente nenhuma)
    estado ← ATUALIZA-ESTADO(estado, ação, percepção)
    regra ← REGRA-CORRESPONDENTE(estado, regras)
    ação ← AÇÃO-DA-REGRA[regra]
    retornar ação
```
> **Mapeamento direto:** os **Bombeiros** do trabalho são deste tipo (sabem a topografia do quadrante).

#### 3. Agente Baseado em Objetivos
- Além de saber o estado do mundo, possui **informação de objetivo** descrevendo situações desejáveis.
- Combina objetivo com o modelo para escolher ações que levem a esse objetivo.
- Mais flexível que reativos: o conhecimento que dá suporte às decisões é **explícito e modificável**.
> **Mapeamento direto:** o **Socorrista Sequencial** persegue uma "Lista de Resgates" (objetivo) seguindo FIFO.

#### 4. Agente Baseado em Utilidade
- Quando há múltiplos caminhos para o objetivo, ou objetivos conflitantes, usa uma **função de utilidade** que mapeia estados (ou histórias de estados) em um número real.
- Permite decisões racionais sob trade-offs e incerteza.
> **Mapeamento direto:** o **Socorrista Otimizador** calcula utilidade (distância) e escolhe sempre a vítima mais próxima.

---

## Aula 04 — Programação Orientada a Agentes e Arquitetura BDI

### Origem e contexto
- Linguagens de **Programação Orientada a Agentes (POA)** começaram em 1993 com Yoav Shoham (*"Agent-Oriented Programming"*).
- Inspiradas em **Inteligência Artificial Distribuída** e **Sistemas Multiagentes (SMA)**.
- Baseadas na arquitetura **BDI** (Beliefs-Desires-Intentions): noções mentalísticas (como humanos raciocinam) ajudam a programar agentes.

### Sistemas Multiagentes (SMA)
- Construção de sistemas a partir de **entidades autônomas (agentes)** que interagem em um **ambiente compartilhado (sociedade)**.
- Cada agente: capacidades específicas + objetivos próprios.
- Necessitam de **mecanismos de interação e coordenação**.

#### Dois grandes tipos de SMA
- **Reativos:** comportamento inteligente emerge de muitos agentes simples (ex.: insetos).
- **Cognitivos:** comportamento inteligente vem de poucos agentes com grande capacidade computacional (ex.: humanos).

### Autonomia e conhecimento limitado
- Agente é **autônomo** quando age por **decisão própria** com base em representação dos próprios interesses.
- Diferença chave entre **agente** e **objeto computacional** = **autonomia**.
- Em SMA, conhecimento do ambiente é geralmente **incompleto/limitado** — decisões baseadas só na parte do mundo percebida.

### Definições básicas (modelo genérico de agente)
- **Percepção** — perceber alterações do ambiente.
- **Ações** — provocar alterações no ambiente.
- **Comunicação** — uma ação possível é se **comunicar com outros agentes**. *(Crítico para t1-agents: Drones↔BDI, BDI↔Bombeiros, BDI↔Socorristas.)*
- **Representação** — representação simbólica daquilo que o agente acredita.
- **Motivação** — necessária porque o agente é autônomo.
- **Deliberação** — capacidade de decidir entre ações qual aproxima o objetivo.
- **Aprendizagem** — pode aplicar técnicas de IA para melhorar a deliberação ao longo do tempo.

### Arquitetura BDI

#### Os três componentes mentais
- **Beliefs (Crenças):** o que o agente *sabe* sobre o estado do ambiente e dos outros agentes (inclusive si).
- **Desires (Desejos):** estados do mundo que o agente *quer atingir*.
  - **Objetivos (Goals):** subconjunto de desejos **compatíveis entre si** (não-conflitantes).
- **Intentions (Intenções):** **sequências de ações específicas** que o agente *se compromete* a executar para atingir determinado objetivo.

#### Funções da arquitetura
- **Função Revisora de Crenças (FRC):** recebe informação sensorial → consulta crenças anteriores → atualiza crenças refletindo novo estado.
- **Função Geradora de Opções (FGO):** verifica que novas alternativas de estados a atingir são relevantes para os interesses do agente. Considera **crenças e intenções**.
- Atualização de objetivos:
  1. Observação do ambiente para determinar novos objetivos.
  2. Necessidade de objetivos intermediários para atingir objetivos maiores.
- **Função Filtro:** atualiza o conjunto de **intenções** com base em crenças e desejos atualizados e nas intenções já existentes. **É a função deliberativa.**
- **Função de Ação:** com intenções já atualizadas, escolhe a **ação específica** a executar.

> **Mapeamento direto:** o **Comandante BDI** do trabalho t1-agents segue exatamente esta arquitetura.
> - Crenças: relatórios dos Drones (focos de fogo, vítimas, status de Bombeiros/Socorristas).
> - Desejos: cidade sem fogo + todas vítimas salvas o quanto antes.
> - Intenções:
>   - **Plano de Incêndio** — despachar Bombeiro do quadrante X. Exceção: vários focos em X ⇒ realocar Bombeiro ocioso de outro quadrante.
>   - **Plano de Resgate** — dividir vítimas entre Socorrista Sequencial e Otimizador.

---

## Aula 05 — Estratégias de Busca: Formulação de Problemas

### Quando usar busca
- Agentes reativos não funcionam se o número de regras condição-ação cresce demais.
- Solução: **agente baseado em objetivo** chamado **agente de resolução de problemas**.

### O que é busca em IA
> Comparar diferentes sequências de ações possíveis para escolher a melhor.

Ciclo do agente: **Formular objetivo → buscar → executar.**

### Exemplo clássico: Romênia
- Estado inicial: em **Arad**.
- Objetivo: **estar em Bucareste**.
- Estados: cidades. Ações: dirigir entre cidades.
- Solução: sequência de cidades, ex.: `Arad, Sibiu, Fagaras, Bucareste`.

### Formulação de um problema (4 itens)
1. **Estado inicial** — ex.: "em Arad".
2. **Ações / função sucessora** `S(x)` — conjunto de pares `<ação, estado_resultante>`.
   - Ex.: `S(Arad) = {<Arad→Zerind, Zerind>, …}`.
3. **Teste de objetivo** — explícito (`x = "em Bucareste"`) ou implícito (`Cheque-mate(x)`).
4. **Custo de caminho** — aditivo. `c(x, a, y) ≥ 0`.

- **Solução** = sequência de ações que leva do estado inicial ao objetivo.
- **Solução ótima** = solução com **menor custo de caminho**.

### Pseudocódigo do agente solucionador simples
```
function FUNCAO_DO_AGENTE(percepções) return ação
    static seq        // sequência de ações, inicialmente vazia
           estado     // descrição do estado atual
           objetivo   // o objetivo
           problema   // a formulação do problema
    estado = ATUALIZAR_ESTADO(estado, percepções)
    if (seq == null) do
        objetivo = FORMULAR_OBJETIVO(estado)
        problema = FORMULAR_PROBLEMA(estado, objetivo)
        seq = BUSCA(problema)
    ação = FIRST(seq)
    seq = RESTO(seq)
    return ação
```

### Espaço de estados
- Conjunto de **todos os estados acessíveis** a partir do estado inicial.
- Pode ser visto como **grafo**: nós = estados; arestas = ações.
- O espaço é uma **abstração** do mundo real.
  - Estado abstrato = conjunto de estados reais.
  - Ação abstrata = combinação de ações reais.
  - Solução abstrata = conjunto de caminhos reais.

### Outros exemplos
- **Mundo do aspirador de pó (8 estados)** — estado pela posição + sujeira; ações esquerda/direita/aspirar; custo 1 por passo.
- **Puzzle de 8 peças** — estado pela posição das peças + espaço vazio; ações deslocam o vazio; teste de objetivo verifica configuração-alvo.

### Problemas reais que se modelam por busca
- **Roteamento** (redes, viagens aéreas, planejamento militar).
- **Tour** (visitar cada ponto pelo menos uma vez).
- **Caixeiro viajante** (visitar cada cidade exatamente uma vez, menor caminho).
- **Layout VLSI** (chips).
- **Projeto de proteínas**.
- **Pesquisas na Web** (grafos de páginas conectadas).

### Busca de soluções — algoritmo genérico de árvore
```
function ARVORE_DE_BUSCA(problema, estratégia) return solução ou falha
    inicializa a árvore com o estado inicial
    while (true) do
        if não há candidatos para expandir then return falha
        if o nó representa o estado objetivo then return solução
        expandir nó e adicionar resultado à árvore
```

### Critérios de avaliação de uma estratégia de busca
- **Completeza:** sempre encontra solução se ela existe?
- **Complexidade de tempo:** nº de nós gerados.
- **Complexidade de espaço:** nº máximo de nós em memória.
- **Otimização:** encontra a solução **ótima**?

### Métricas de complexidade
- **b** — fator de ramificação máximo da árvore (nº máx. de sucessores de qualquer nó).
- **d** — profundidade do nó-objetivo **menos profundo**.
- **m** — comprimento máximo de qualquer caminho no espaço de estados (pode ser ∞).

---

## Aula 06 — Estratégias de Busca II: Busca Cega

### Busca cega (sem informação)
- Usa **apenas a definição do problema** — só geram sucessores e testam objetivo.
- Distinguem-se pela **ordem em que os nós são expandidos**.

### Cinco estratégias cegas
1. Busca em extensão (BFS — Breadth-First).
2. Busca de custo uniforme.
3. Busca em profundidade (DFS — Depth-First).
4. Busca em profundidade limitada.
5. Busca de aprofundamento iterativo.

### 1. Busca em Extensão (BFS)
- Expande o nó **não-expandido mais perto da raiz**.
- Implementação: **fila FIFO** (novos itens entram no final).
- Propriedades:
  - **Completa:** Sim (se b finito).
  - **Tempo:** `1 + b + b² + … + b^d + b(b^d − 1) = O(b^{d+1})`.
  - **Espaço:** `O(b^{d+1})` — mantém todos os nós em memória.
  - **Ótima:** Sim, se todas as ações têm o mesmo custo.

#### Tempo & memória (b = 10, 10.000 nós/s, 1 KB/nó)
| Profundidade | Nós | Tempo | Memória |
|---|---|---|---|
| 2 | 1.100 | 0,11 s | 1 MB |
| 4 | 111.100 | 11 s | 106 MB |
| 6 | 10⁷ | 19 min | 10 GB |
| 8 | 10⁹ | 31 h | 1 TB |
| 10 | 10¹¹ | 129 dias | 101 TB |
| 12 | 10¹³ | 35 anos | 10 PB |
| 14 | 10¹⁵ | 3.523 anos | 1 EB |

### 2. Busca de Custo Uniforme
- Expande o nó com **menor custo de caminho acumulado**.
- Implementação: **fila ordenada por custo**.
- Equivale a BFS quando todos os custos são iguais.
- Propriedades:
  - **Completa:** Sim, se custo de cada passo ≥ ε > 0.
  - **Tempo / Espaço:** `O(b^{C*/ε})`, onde C* é custo da solução ótima.
  - **Ótima:** Sim — nós expandidos em ordem crescente de custo.

### 3. Busca em Profundidade (DFS)
- Expande o nó **não-expandido mais profundo**.
- Implementação: **fila LIFO = pilha**.
- Propriedades:
  - **Completa:** **Não** — falha em espaços infinitos ou com loops. Modificada para evitar repetidos é completa em espaços finitos.
  - **Tempo:** `O(b^m)` — péssimo se m ≫ d. Pode ser eficiente se há muitas soluções.
  - **Espaço:** `O(b·m)` — **linear** (118 KB vs 10 PB de BFS para b=10, d=m=12).
  - **Ótima:** **Não**.

### 4. Busca em Profundidade Limitada
- DFS com limite de profundidade `l` — nós com profundidade `l` não têm sucessores.
- Implementação **recursiva**.
- Propriedades:
  - **Completa:** Não — solução pode estar além do limite.
  - **Tempo:** `O(b^l)`.
  - **Espaço:** `O(b·l)`.
  - **Ótima:** Não.

### 5. Busca de Aprofundamento Iterativo
- Usa DFS com `l` aumentando gradualmente: `l = 0, 1, 2, …` até achar objetivo.
- Encontra o melhor limite automaticamente quando profundidade alcança `d`.
- Propriedades:
  - **Completa:** Sim.
  - **Tempo:** `(d+1)b⁰ + d·b¹ + (d−1)b² + … + b^d = O(b^d)`.
  - **Espaço:** `O(b·d)`.
  - **Ótima:** Sim, se custo de passo = 1.

### Estados repetidos
- Expandir nós já visitados desperdiça tempo e pode causar **loops infinitos**.
- Pode transformar problema **linear em exponencial**.
- **Detecção:** comparar nó a expandir com nós já visitados; se já visitado, descartar. Lista **"closed"** guarda os já visitados → busca passa a percorrer um **grafo**, não árvore.

### Resumo da aula
- Formulação de problemas exige **abstração** do mundo real.
- Há várias estratégias de busca cega.
- **Aprofundamento iterativo** combina o melhor de BFS (completeza/otimalidade) e DFS (memória linear).

---

## Mapeamento Aulas → Trabalho t1-agents

> Tradução direta dos conceitos teóricos para os 5 perfis exigidos no trabalho **Sistema de Gestão de Emergências em uma Smart City**.

### Resumo do enunciado (referência rápida)
- Cidade = grade `n × n` dividida em **4 quadrantes (Q1–Q4)**.
- Eventos aleatórios: **focos de incêndio** e **vítimas**.
- Linguagem: **Python + Pygame**. Apresentação: **07/04/2026**. Grupos de até 4.

### Perfis × Aulas

| Perfil do trabalho | Tipo de agente (Aula 03/04) | Conceitos-chave a aplicar |
|---|---|---|
| **Drones de Vigilância** | Reativo Simples | Regra condição-ação `se sensor=Fogo então enviar(BDI, x, y)`. Não tem memória, não decide. PEAS: P=cobertura/repasse de eventos; E=grade; A=movimento + envio de mensagem; S=sensor de célula. |
| **Bombeiros (1 por quadrante)** | Reativo Baseado em Modelos | Mantém **estado interno**: quadrante de origem, topografia, alvo atual recebido do BDI. Move-se até a coordenada e altera o ambiente (apaga fogo). **Não busca fogo sozinho** — depende de despacho. |
| **Socorrista Sequencial** | Baseado em Objetivos | "Lista de Resgates" = objetivo. **FIFO estrito** — planeja caminho até a vítima 1, ignora proximidade da vítima 2. Pode usar **BFS / busca cega** (Aula 06) para o caminho até cada vítima. |
| **Socorrista Otimizador** | Baseado em Utilidade | **Função de utilidade = distância**. Escolhe a vítima **mais próxima** primeiro. **Recalcula rota ótima após cada salvamento**. Métrica natural: distância de Manhattan na grade. |
| **Comandante Central** | **BDI** (Aula 04) | **Crenças:** mapa atualizado por relatórios dos Drones (focos, vítimas, status dos demais agentes). **Desejos:** cidade sem fogo + vítimas salvas o quanto antes. **Intenções:** Plano de Incêndio (despacho 1:1 por quadrante; redirecionamento dinâmico se ≥2 focos em um quadrante) + Plano de Resgate (divide vítimas entre Sequencial e Otimizador). |

### Características do ambiente do trabalho (Aula 03)
- **Parcialmente observável** — BDI só "vê" via Drones.
- **Estocástico** — eventos aparecem aleatoriamente.
- **Sequencial** — ações têm efeito de longo prazo (despacho hoje, fogo apagado depois).
- **Dinâmico** — surgem novos focos/vítimas enquanto agentes se movem.
- **Discreto** — grade `n × n`.
- **Multi-agente cooperativo** — todos colaboram via BDI.

### Comunicação entre agentes (Aula 04)
Implementar canal de mensagens (fila/pub-sub interno):
- `Drone → BDI`: `{tipo: "Fogo"|"Vítima", x, y, drone_id}`.
- `BDI → Bombeiro`: `{ação: "ApagarFogo", coord, prioridade}`.
- `BDI → Socorrista`: `{ação: "Resgatar", lista_coords}`.
- `Agente → BDI`: `{status: "ocioso"|"executando"|"concluído"}`.

### Métricas para a Medição de Desempenho (Objetivo vs Utilidade)
Critério explícito do enunciado. Calcular e exibir (Pygame ou logs):
- Tempo total para esvaziar a lista de resgates.
- Quantidade de vítimas resgatadas por cada Socorrista.
- Quantidade de **passos** dados na grade (distância total percorrida).
- (Opcional) tempo médio por resgate, vítimas por minuto.

### Algoritmos de busca úteis para path planning (Aulas 05–06)
- **BFS** — caminho mínimo em grade sem pesos (custo = passos). Boa escolha para os Bombeiros e o Socorrista Sequencial.
- **Busca de custo uniforme / Dijkstra** — se células tiverem custos diferentes (ex.: fumaça lenta).
- **Detecção de estados repetidos** — manter conjunto `visited` para evitar loops na grade.
- O Socorrista Otimizador pode usar BFS para distância + critério de utilidade `argmin distância(self, vítima)` antes de cada movimento.

### Checklist técnico (critérios de nota do enunciado)
- [ ] Implementação correta das **5 arquiteturas** (cada agente respeita as restrições da sua).
- [ ] **Fluxo de mensagens** correto (Drones→BDI→Bombeiros/Socorristas).
- [ ] **Métricas comparativas** Objetivo vs Utilidade visíveis.
- [ ] **Redirecionamento dinâmico** dos Bombeiros.
- [ ] Gerenciamento explícito de **Desejos e Intenções** do BDI (FRC, FGO, Filtro, Ação — Aula 04).
