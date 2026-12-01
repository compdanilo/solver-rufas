# Documentação técnica

Solver de ração diária de melhor custo-benefício para uma vaca leiteira (exigências do NASEM 2021), integrado ao RuFaS.
Danilo Martins Compasso e Keity Moraes, Sistemas de Informação, IFG Goiânia. Pesquisa Operacional.

## 1. Objetivo

Dados o estado de uma vaca (peso, dias em lactação, paridade, produção e composição do leite) e um cardápio com preços, calcular quantos quilos de matéria seca de cada alimento ela deve receber por dia na ração de melhor custo-benefício. O benefício é atender as exigências do NASEM 2021 (energia, proteína, minerais, fibra e consumo); entre as rações que o atendem, a de melhor custo-benefício é a de menor gasto. Por isso o benefício entra no modelo como restrição e o custo como objetivo. O cálculo é feito por vaca, e não para o grupo.

## 2. Modelo matemático

**Variáveis.** $x_j \ge 0$ é a quantidade, em kg de matéria seca por dia, do alimento $j$. São 7 variáveis no cardápio base, todas contínuas.

**Objetivo (custo, linear).** Minimiza-se o gasto entre as rações que entregam o benefício exigido.

$$\min_x \; C(x)=\sum_j p_j x_j$$

com $p_j$ em R\$ por kg de matéria seca.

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

As restrições em porcentagem são lineares porque a soma das quantidades é positiva. Por exemplo, $\sum_j n_j x_j/\sum_j x_j \ge 25$ equivale a $\sum_j (n_j-25)x_j \ge 0$.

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

## 7. Integração ao RuFaS

- `LPWarmStartRationOptimizer` é subclasse de `RationOptimizer`.
- Cada curral tem a opção `individual_feeding_mode`: `none` (padrão, comportamento original), `individual` (uma ração por vaca) e `base_concentrate` (base comum mais concentrado individual).
- `IndividualFeedingPen` estende `Pen`. A ração do curral passa a ser a média das rações individuais, para manter coerente a demanda de alimento.

O front end (`frontend/`) é uma demonstração à parte: importa os módulos do RuFaS, mas não lê uma simulação em andamento e não grava nada de volta. Contém a tabela do curral, a calculadora de vaca nova e o curral comparativo animado.

## 8. Como reproduzir

```bash
# 1. clonar o RuFaS (branch dev) e copiar RUFAS/ e tests/ deste repositório por cima
# 2. experimentos
python experiments/capture_herd.py      # captura o curral
python experiments/run_experiments.py   # validação
python experiments/e7_convexity.py      # teste de convexidade
python experiments/e8_global_search.py  # busca global
python experiments/e9_compare.py        # comparação com o RuFaS
# 3. front end
python frontend/server.py
```

## 9. Referências

- NASEM (2021). *Nutrient Requirements of Dairy Cattle*, 8ª ed. National Academies Press.
- RuFaS, Ruminant Farm Systems: https://github.com/RuminantFarmSystems/RuFaS
