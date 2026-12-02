# Documentação técnica

Solver de ração diária de melhor custo-benefício para uma vaca leiteira (exigências do NASEM 2021), integrado ao RuFaS.
Danilo Martins Compasso e Keity Moraes, Sistemas de Informação, IFG Goiânia. Pesquisa Operacional.

## 1. Objetivo

Dados o estado de uma vaca (peso, dias em lactação, paridade, produção e composição do leite) e um cardápio com preços, calcular quantos quilos de matéria seca de cada alimento ela deve receber por dia na ração de melhor custo-benefício. O benefício é atender as exigências do NASEM 2021 (energia, proteína, minerais, fibra e consumo); entre as rações que o atendem, a de melhor custo-benefício é a de menor gasto. Por isso o benefício entra no modelo como restrição e o custo como objetivo. O cálculo é feito por vaca, e não para o grupo.

## 2. Modelo matemático

**Variáveis.** $x_j \ge 0$ é a quantidade, em kg de matéria seca por dia, do alimento $j$. São 7 variáveis no cardápio base, todas contínuas.

**Objetivo (custo, linear).** Minimiza-se o gasto entre as rações que entregam o benefício exigido.

$$\min_x C = p_1 x_1 + p_2 x_2 + \dots + p_7 x_7$$

em que $p_1,\dots,p_7$ são os preços dos 7 alimentos do cardápio base (R\$ por kg de matéria seca) e $x_1,\dots,x_7$ as quantidades de cada um. O custo é a soma de preço vezes quilos de cada alimento.

![Função objetivo: custo da ração em função das quantidades](img/grafico_funcao_objetivo.png)

**Restrições.**

$$g_i(x)\ge 0,\quad i=1,\dots,m \qquad l_j\le x_j\le u_j$$

| Restrição | Forma em $x$ |
| --- | --- |
| Energia líquida de lactação ≥ exigência | não linear (quadrática) |
| Proteína metabolizável entre a exigência e 1,5 × a exigência | não linear, não suave |
| Cálcio e fósforo ≥ exigência | linear |
| FDN total entre 25% e 45% da matéria seca | linear |
| FDN de forragem ≥ 15% da matéria seca | linear |
| Gordura ≤ 7% da matéria seca | linear |
| Consumo de matéria seca entre o mínimo e o máximo | linear |
| Limites de inclusão de cada alimento | linear |

As restrições em porcentagem são lineares porque a soma das quantidades é positiva. Por exemplo, para o FDN, em que $n_j$ é o teor de FDN (%) do alimento $j$:

$$\frac{n_1 x_1 + n_2 x_2 + \dots + n_7 x_7}{x_1 + x_2 + \dots + x_7} \ge 25 \quad\Longleftrightarrow\quad (n_1-25)x_1 + (n_2-25)x_2 + \dots + (n_7-25)x_7 \ge 0$$

Basta multiplicar os dois lados por $x_1+\dots+x_7>0$ e passar o 25 para o lado esquerdo.

**Por que a energia não é linear.** A digestibilidade do FDN depende do amido total e do consumo da ração inteira:

$$dNDF_j = dNDF_j^{base} - 0{,}0059(\text{Amido}_{total}-26) - 1{,}1\left(\tfrac{DMI}{PC}-0{,}035\right)$$

Como essa digestibilidade multiplica $x_j$, a energia contém produtos $x_j x_k$.

**Classificação.** Programação não linear com objetivo linear, restrições não lineares e variáveis contínuas. Não é programação inteira.

## 3. Método

Dois estágios, ambos usando as restrições e o calculador de exigências do próprio RuFaS:

1. **PL sequencial com região de confiança (HiGHS).** Em cada passo, as restrições são linearizadas no ponto atual (gradientes por diferenças finitas) e resolve-se um PL limitado a uma caixa de lado $\Delta_k$. O passo é aceito se as restrições verdadeiras melhoram; senão a caixa diminui.
2. **SLSQP (programação quadrática sequencial).** Parte da solução do estágio 1 e refina até as condições KKT.

Os dois estágios existem porque o SLSQP depende do ponto inicial e pode falhar longe da região viável. O estágio 1 é barato e deixa o ponto próximo. Isso também torna o resultado determinístico.

Se não existe ração viável com o cardápio, a vaca mantém a ração do curral e a simulação registra um aviso.

## 4. Garantias e limites

- A ração devolvida é viável e satisfaz as condições KKT. É um **ótimo local**.
- O **ótimo global não foi provado**. O teste de convexidade na energia deu autovalores da Hessiana entre −0,05 e +0,006 (quase côncava, não côncava). A proteína tem curvatura mista e grande. A região viável, portanto, não é convexa.
- Evidências a favor do ótimo global: 5 pontos iniciais aleatórios por vaca diferem menos de 0,1% no custo (65 vacas), e uma busca global por evolução diferencial em 8 vacas chega ao mesmo custo.
- O ótimo é válido dentro do modelo. Os preços são estimativas declaradas, exceto o milho (CEPEA, 19/11/2026) e o farelo de soja do cardápio ampliado (Agrolink, 24/11/2026).
- Linearizar em torno da vaca média e resolver um PL viola as restrições do NASEM em 51 de 64 vacas comparáveis e é inviável para 14. A linearização só serve como aproximação dentro do estágio 1.

## 5. Preços-sombra

Nas 65 vacas com solução, as restrições ativas no ótimo são: energia (65), FDN máximo (51), consumo máximo (20), cálcio (11), proteína metabolizável mínima (10) e fósforo (10). O multiplicador da energia é o preço-sombra: mediana de R\$ 0,25 por Mcal, máximo R\$ 8,00. O da proteína tem mediana 0 e vale R\$ 0,36 em 10 vacas.

## 6. Validação com o curral capturado

Curral capturado do RuFaS no dia 30 de simulação: 78 vacas, 7 alimentos.

| | RuFaS (ração única) | Solver (ração individual) |
| --- | --- | --- |
| Vacas em déficit | 38 de 78 | 10 de 78 |
| Vacas sem solução | – | 13 (mantêm a ração do curral; 10 delas em déficit) |
| Custo por vaca por dia | R\$ 15,68 (igual para todas) | R\$ 16,38 em média nas 65 atendidas |
| Vacas acima do consumo máximo | 29 | 0 |

O solver gasta mais nas 65 atendidas porque deixa de subalimentar vacas exigentes. Nas 37 vacas que a ração única já atendia, o custo médio cai de R\$ 15,68 para R\$ 14,20. Nas 28 que ela não atendia, o solver paga R\$ 19,27 para cumprir as exigências. Uma ração única só sai mais barata no total porque deixa vacas em falta. As 29 vacas acima do consumo máximo teriam de comer mais do que conseguem; se comerem menos, o déficit real do RuFaS é maior que 38.

As 13 vacas sem solução têm exigência extrema. Acrescentando farelo de soja, farelo de canola e casca de soja ao cardápio, 11 dessas 13 passam a ter solução (76 de 78 no total). O limite é o cardápio, não o método.

## 7. Comparação no mesmo ambiente do RuFaS

A comparação anterior (curral capturado, dia 30) é um retrato de um dia. Para comparar durante um período e no mesmo ambiente, o RuFaS original roda por 365 dias (mesmo rebanho, semente, clima e preços em reais) e, a cada formulação do curral de lactação (a cada 30 dias), o solver calcula a ração das **mesmas vacas, no mesmo dia e no mesmo estado**, sem devolver nada à simulação. Os dois são avaliados pela mesma função de exigências do RuFaS. Código: `experiments/sim_shadow.py` e `experiments/e12_sombra.py`.

Duas simulações separadas (uma por modo) não servem como comparação principal, porque a alimentação altera o rebanho e as populações divergem (só 86% das vacas-dia em comum). Elas estão em `experiments/e11_simulacao.py` e, restritas às vacas comuns, dão o mesmo resultado.

| 5 sementes, 365 dias | RuFaS original | Solver (uma por vaca) |
| --- | --- | --- |
| Vacas em déficit | 43,8% ± 1,4 | **18,8% ± 1,8** |
| Déficit de energia / proteína / fósforo | 39,1% / 29,3% / 12,4% | 12,3% / 18,9% / 1,9% |
| Custo médio por vaca/dia | R$ 14,13 | R$ 15,72 |
| Custo nas vacas que a ração única já atende | R$ 14,16 | R$ 13,74 |
| Vacas em que a ração individual é mais barata | | 60% |
| Vacas sem solução (mantêm a ração do curral) | | 13,5% |

O déficit do RuFaS original fica entre 39% e 51% o ano todo, e o do solver entre 10% e 28%. O déficit do solver cresce ao longo do ano porque aumenta a fração de vacas sem solução com 7 alimentos (de 1% no dia 1 para cerca de 22% no dia 361); o gargalo é o cardápio, e não o método.

Para separar o efeito de *otimizar* do de *individualizar*, uma ração única otimizada pelo mesmo solver (exigência média do curral) deixa 31 das 78 vacas do curral capturado em déficit, contra 38 do RuFaS e 10 do solver individual: o ganho vem de individualizar.

![Déficit de vacas ao longo dos 365 dias, RuFaS original vs solver](img/grafico_deficit_no_tempo.png)

## 8. Sensibilidade

**No ambiente simulado (365 dias).** Um dado por vez: preço de cinco alimentos (−20% e +20%) e intervalo de formulação (15 e 60 dias). O solver reduz o déficit em todos os 13 cenários (de 42–46% para 18–25%). O custo acompanha o preço do alimento que domina a ração (silagem de gramínea: −20% leva o custo do solver de R$ 15,72 para R$ 13,52; +20% leva a R$ 17,11). Preços do milho e do farelo de sangue quase não mexem no custo. Reformular a cada 15 ou 60 dias não muda o resultado de forma relevante. A tabela completa está em `docs/DADOS.md` e no front end.

![Sensibilidade nos 13 cenários simulados](img/grafico_sensibilidade_cenarios.png)

**No curral capturado (78 vacas, solver).** Custo médio base R$ 16,38 nas 65 vacas com solução.

| Dado alterado | Vacas com solução | Variação do custo médio |
| --- | --- | --- |
| Preço da silagem de gramínea −20% / +20% | 65 / 65 | −13,8% / +8,4% |
| Preço da silagem de leguminosa −20% / +20% | 65 / 65 | −6,9% / 0,0% |
| Preço da silagem de milho −20% / +20% | 65 / 65 | −4,7% / +1,5% |
| Preço do milho grão −20% / +20% | 65 / 65 | −2,9% / +1,7% |
| Preço do farelo de sangue −20% / +20% | 65 / 65 | −1,2% / +0,9% |
| Exigência de energia −10% / +10% | 75 / 55 | −20,3% / +42,3% |
| Exigência de proteína −10% / +10% | 65 / 65 | −0,9% / +1,0% |

A dieta só muda quando o preço cruza o de um substituto: com +20% na gramínea (R$ 0,54, acima dos R$ 0,50 da leguminosa), o solver troca cerca de 24 kg de gramínea por leguminosa. A exigência de energia é o dado mais sensível, porque é restrição ativa em todas as vacas e é quadrática (custo marginal crescente), o que combina com o preço-sombra mediano de R$ 0,25 por Mcal. Os preços que mais merecem cotação real são os da silagem de gramínea, da silagem de milho e do milho grão.

![Sensibilidade do custo aos preços](img/grafico_sensibilidade_precos.png)

## 9. Integração ao RuFaS

Resumo: o solver entra por uma opção de entrada por curral, `individual_feeding_mode` (`none` por padrão, `individual`, `base_concentrate`). `LPWarmStartRationOptimizer` é subclasse de `RationOptimizer` e `IndividualFeedingPen` estende `Pen`; só `herd_manager.py` e o esquema de entrada foram alterados. Vaca sem solução mantém a ração do curral. O passo a passo (como ligar, rodar, conferir e levar para outro clone) está em [INTEGRACAO.md](INTEGRACAO.md).

O front end (`frontend/`) usa o mesmo código: tabela do curral, calculadora de vaca nova, curral comparativo animado e a seção de simulação, que roda o RuFaS por 30 a 365 dias e mostra o déficit do original e do solver nas mesmas vacas. Os dados gerados estão descritos em [DADOS.md](DADOS.md).

## 10. Como reproduzir

Na raiz deste repositório (o RuFaS completo com o solver), com Python 3.12 ou 3.13:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e . flask
export PYTHONPATH=.

# testes
python -m pytest tests/test_biophysical/test_animal/test_ration tests/test_biophysical/test_animal/test_individual_feeding_pen.py -q

# experimentos no curral capturado
python experiments/run_experiments.py      # e1 a e6
python experiments/e7_convexity.py         # convexidade
python experiments/e8_global_search.py     # busca global
python -m experiments.e9_compare           # comparação com o RuFaS
python -m experiments.e10_justo_sensib comp && python -m experiments.e10_justo_sensib sens

# simulações de 365 dias no mesmo ambiente (cada cenário leva alguns minutos)
python -m experiments.e12_sombra 365 0 & python -m experiments.e12_sombra 365 1
python -m experiments.sim_summary frontend/sim.json && python frontend/build_index.py

# front end
python frontend/server.py                  # http://127.0.0.1:5000
```

## 11. Referências

- NASEM (2021). *Nutrient Requirements of Dairy Cattle*, 8ª ed. National Academies Press.
- RuFaS, Ruminant Farm Systems: https://github.com/RuminantFarmSystems/RuFaS
