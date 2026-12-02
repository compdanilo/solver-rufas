# Dados gerados

Tudo o que os experimentos produzem fica em `experiments/` e `frontend/`. Os scripts que geram cada arquivo estão indicados.

## Curral capturado

| Arquivo | Conteúdo | Gerado por |
| --- | --- | --- |
| `experiments/herd.pkl`, `herd2.pkl` | Objetos reais do RuFaS no dia 30: 78 vacas (peso, DIM, paridade, exigências NASEM, metano, nitrogênio da urina), os 7 alimentos, a ração única do curral e o padrão nutricional | `experiments/capture_herd.py` |
| `frontend/data.json`, `data.min.json` | O mesmo curral já resolvido pelo solver, para o front end (ração, custo, restrições ativas, preços-sombra, folgas da ração do RuFaS) | `experiments/dump_frontend.py` |

## Experimentos no curral capturado (preços em reais)

Preços em `experiments/README_precos.md`. Os arquivos `results_*_exemplo.json` usam os preços fictícios do exemplo do RuFaS.

| Arquivo | O que mede | Resultado principal |
| --- | --- | --- |
| `results_e1.json` | Solver contra o otimizador original, 5 sementes por vaca | 65 de 78 vacas com solução; mesma taxa de sucesso; 8,4 iterações contra 17 e resultado determinístico |
| `results_e2.json` | Restrições ativas e preços-sombra | Energia ativa em 65 de 65; preço-sombra mediano da energia R$ 0,25 por Mcal |
| `results_e3.json` | PL linearizado na vaca média | Viola o NASEM em 51 de 64 vacas; inviável em 14 |
| `results_e5.json` | Base comum mais concentrado, busca no parâmetro θ | Curva de custo não unimodal; 21 de 78 vacas sem solução no melhor θ |
| `results_e6.json` | Cardápio de 7 contra 10 alimentos | Vacas com solução: 65 para 76 |
| `results_e7.json` | Hessiana das restrições em 150 rações por vaca (13 vacas) | Energia quase côncava (autovalores −0,05 a +0,006); proteína com curvatura mista e grande |
| `results_e8.json` | Busca global (evolução diferencial) em 8 vacas | Mesmo custo do solver (diferença menor que 0,0001%) |
| `results_e9.json` | Ração única do RuFaS contra solver nas 78 vacas (folgas por restrição) | RuFaS: 38 vacas em déficit; solver: 10 (as 13 sem solução ficam com a ração do curral) |
| `results_e10_comp.json` | Comparação em populações iguais, com uma ração única otimizada pelo mesmo solver | Déficit 38 (RuFaS), 31 (única otimizada), 10 (por vaca) |
| `results_e10_sens.json` | Sensibilidade no curral capturado: preços ±20% e exigências ±10% | Energia ±10% muda o custo em −20% e +42%; preços de gramínea ±20% em −14% e +8% |

Cada `results_e10_*.json` tem, por vaca, a folga de cada restrição (`g_pen`, `g_avg`, `g_ind`: ração do RuFaS, ração única otimizada, ração individual), o custo e se o solver teve solução.

## Simulações de 365 dias no RuFaS

Geradas por `experiments/e12_sombra.py` (comparação no mesmo ambiente, `sim_shadow.py`) e `experiments/e11_simulacao.py` (duas simulações separadas, `sim_recorder.py`).

| Arquivo | Conteúdo |
| --- | --- |
| `experiments/sim/sombra_<cenário>_365d.jsonl` | Uma linha por formulação do curral de lactação, com todas as vacas: para cada uma, `stock` (ração única do RuFaS) e `solver` (ração individual), cada um com `e` (balanço de energia, Mcal), `mp` (proteína metabolizável fora dos limites), `ca`, `p`, `dmi` e `cost` (R$/dia); `solver.fb` indica vaca sem solução (mantém a do curral) |
| `experiments/sim/<cenário>_s<semente>_{none,individual}_365d.jsonl` | As duas simulações separadas (RuFaS original e RuFaS com o solver ligado) |
| `frontend/sim.json` | Resumo por cenário (série no tempo e totais), usado pelo front end. Gerado por `python -m experiments.sim_summary frontend/sim.json` |

Cenários: `base_s42` a `base_s46` (cinco sementes); `gram`, `leg`, `silmilho`, `milho`, `sangue` com `_m20` e `_p20` (preço −20% e +20% do alimento); `int15` e `int60` (formulação a cada 15 e 60 dias).

**Definição de déficit** (a mesma para os dois lados): energia abaixo de −0,05 Mcal ou proteína metabolizável fora dos limites do RuFaS, avaliados pela função de exigências do próprio RuFaS.

### Resultados

Média de 5 sementes, 365 dias (cerca de 1.150 vacas-dia por semente):

| | RuFaS original | Solver |
| --- | --- | --- |
| Vacas em déficit | 43,8% ± 1,4 | 18,8% ± 1,8 |
| Custo médio por vaca/dia | R$ 14,13 | R$ 15,72 |
| Custo nas vacas que a ração única já atende | R$ 14,16 | R$ 13,74 |
| Vacas sem solução (mantêm a ração do curral) | | 13,5% |

O solver reduz o déficit em todos os 13 cenários de sensibilidade (de 42–46% para 18–25%). A semente 43 termina no dia 150 por um erro do RuFaS original.

### Por que a comparação principal não usa duas simulações separadas

A alimentação muda o rebanho (peso, saúde, abates), então duas simulações com modos diferentes passam a ter vacas diferentes: no dia 61, por exemplo, 82 contra 84 vacas, e só 86% das vacas-dia existem nas duas. A comparação "sombra" calcula as duas rações para as mesmas vacas, no mesmo dia e no mesmo estado, e por isso é a principal. As simulações separadas, restritas às vacas presentes nas duas, dão o mesmo resultado (déficit 42,4% contra 19,8%, semente 42).
