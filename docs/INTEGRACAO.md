# Integração do solver ao RuFaS

Este documento diz como ligar o solver de ração por vaca no RuFaS, o que mudou no código do simulador, como conferir que funciona e como levar as mudanças para outro clone do RuFaS.

## 1. Resumo

- O solver entra no RuFaS por **uma opção de entrada por curral**: `individual_feeding_mode`. O padrão é `none`, que mantém o comportamento original do RuFaS, sem nenhuma diferença nos resultados.
- Com `individual`, cada vaca do curral de lactação recebe a ração calculada para as exigências dela (NASEM 2021). Com `base_concentrate`, o curral recebe uma base comum e cada vaca um concentrado individual.
- O solver usa as restrições e o calculador de exigências do próprio RuFaS. Nenhuma equação nutricional foi reescrita.
- Se o solver falha ou não há ração viável para uma vaca, ela **mantém a ração do curral** e o RuFaS registra um aviso. A simulação nunca para por causa do solver.

## 2. Como ligar

No arquivo de animais da simulação (por exemplo `input/data/animal/example_freestall_animal.json`), no curral de lactação:

```json
{
  "id": 3,
  "animal_combination": "LAC_COW",
  "...": "...",
  "individual_feeding_mode": "individual"
}
```

| Opção (por curral `LAC_COW`) | Padrão | Significado |
| --- | --- | --- |
| `individual_feeding_mode` | `"none"` | `none`: ração única do curral (RuFaS original). `individual`: uma ração por vaca. `base_concentrate`: base comum mais concentrado individual |
| `individual_feeding_concentrate_feed_ids` | `""` | IDs dos alimentos que podem ser concentrado individual, separados por vírgula (ex.: `"44,23"`). Obrigatório em `base_concentrate` |
| `individual_feeding_max_concentrate` | `8.0` | Máximo de concentrado individual por vaca por dia (kg de matéria seca) |

Só vale para currais de lactação com ração formulada automaticamente. As opções estão descritas no esquema de entrada (`RUFAS/input/metadata/properties/default.json`), então o validador do RuFaS as reconhece.

A frequência de reformulação continua sendo a do RuFaS (`ration.formulation_interval`, 30 dias no exemplo). Os preços vêm do arquivo de alimentos (`purchased_feed_cost`).

## 3. Rodar um exemplo pronto

Na raiz do repositório, com o ambiente ativo (`pip install -e . flask`) e `PYTHONPATH=.`:

```bash
# RuFaS original, 365 dias, preços em reais
python -m experiments.sim_inputs --tag original --dias 365 --modo none --run

# RuFaS com o solver ligado (uma ração por vaca)
python -m experiments.sim_inputs --tag solver --dias 365 --modo individual --run

# Comparação no mesmo ambiente: o RuFaS original roda e, a cada formulação,
# o solver calcula a ração das MESMAS vacas, no mesmo dia e no mesmo estado
python -m experiments.sim_inputs --tag comparacao --dias 365 --sombra --run
```

Sem `--run`, o comando só gera os arquivos de entrada em `input/solver_runs/<tag>/` (alimentos com preços em reais, animais, configuração, tarefa) e imprime o arquivo de tarefas, que pode ser usado direto no `main.py`:

```bash
python main.py -g -c -p input/solver_runs/solver/tm.json
```

Opções úteis: `--semente`, `--intervalo` (15, 30 ou 60 dias) e `--preco 104=1.2 44=0.8` (fator de preço por alimento; 104 = silagem de gramínea, 44 = milho grão).

Os registros por formulação (`.jsonl`) ficam em `experiments/sim/`. O front end (`frontend/server.py`) roda o mesmo procedimento pelo botão "Rodar simulação" e desenha o resultado.

## 4. O que mudou no código do RuFaS

Arquivos **novos** (nada do que já existia foi reescrito):

| Arquivo | Papel |
| --- | --- |
| `RUFAS/biophysical/animal/ration/lp_warm_start_optimizer.py` | `LPWarmStartRationOptimizer`: estágio 1 (PL sequencial com região de confiança, HiGHS), depois o SLSQP do RuFaS. Subclasse de `RationOptimizer` |
| `RUFAS/biophysical/animal/ration/cohort_ration_solver.py` | Adaptador que resolve a ração de uma vaca (ou grupo) com o otimizador acima e confere a viabilidade pelas restrições do RuFaS |
| `RUFAS/biophysical/animal/ration/hybrid_ration_solver.py`, `base_concentrate_planner.py`, `lactation_cohorts.py` | Modo `base_concentrate` e planejamento por coortes |
| `RUFAS/biophysical/animal/individual_feeding_pen.py` | `IndividualFeedingPen`, subclasse de `Pen`: aplica a ração individual e faz a ração do curral ser a média delas |
| `tests/test_biophysical/test_animal/test_ration/`, `test_individual_feeding_pen.py` | Testes das classes novas |

Arquivos **alterados** no RuFaS original, e só isso:

| Arquivo | Mudança |
| --- | --- |
| `RUFAS/biophysical/animal/herd_manager.py` | Ao criar o curral, lê `individual_feeding_mode`. Se for diferente de `none`, usa `IndividualFeedingPen` no lugar de `Pen` e a configura |
| `RUFAS/input/metadata/properties/default.json` | Esquema das três opções novas, todas opcionais, com padrão que preserva o comportamento original |

Como a classe `Pen` não foi alterada e o padrão é `none`, uma simulação sem a opção produz exatamente os mesmos resultados do RuFaS original.

## 5. Como a ração individual entra na simulação

1. O RuFaS formula a ração do curral como sempre (`Pen.formulate_optimized_ration`).
2. `IndividualFeedingPen` chama o solver uma vez por vaca de lactação, com as exigências dela (que já incluem dias em lactação, paridade e leite) e o peso, o metano e o nitrogênio da urina dela.
3. Para cada vaca com solução, o suprimento de nutrientes passa a ser o da ração individual, e a ingestão de matéria seca e de fósforo é atualizada.
4. `Pen.ration` passa a ser a **média** das rações individuais, para a demanda de alimento da fazenda (que usa a ração do curral vezes o número de vacas) continuar igual ao que as vacas de fato comem.
5. Vacas sem solução ficam com a ração do curral; o relatório (`individual_feeding_report()`) conta quantas e registra erros.

## 6. Desempenho

Cerca de **0,03 s por vaca** (medido nas 78 vacas do curral capturado: 2,1 s no total), e cerca de 1 a 3 s por formulação do curral inteiro. Em 365 dias com formulação a cada 30 dias, o custo extra é de poucos segundos por formulação.

## 7. Como conferir que está funcionando

```bash
PYTHONPATH=. python -m pytest tests/test_biophysical/test_animal/test_ration tests/test_biophysical/test_animal/test_individual_feeding_pen.py -q
```

Esperado: todos passam (188 testes de ração). Para a conferência de ponta a ponta:

```bash
PYTHONPATH=. python -m experiments.sim_inputs --tag teste --dias 95 --sombra --run
python - <<'PY'
from experiments.sim_summary import summarize
print(summarize("experiments/sim/teste.jsonl")["total"])
PY
```

Resultado esperado em 95 dias (4 formulações): déficit do RuFaS original perto de 40% das vacas e do solver perto de 17%.

## 8. Levar para outro clone do RuFaS

1. Copie os arquivos novos da tabela da seção 4 (`RUFAS/biophysical/animal/individual_feeding_pen.py`, `RUFAS/biophysical/animal/ration/*` novos e os testes).
2. Aplique as duas alterações pequenas: o trecho de criação do curral em `herd_manager.py` (linhas que leem `individual_feeding_mode`) e as três propriedades em `default.json`.
3. Instale a dependência do estágio 1 (HiGHS, que vem com `scipy`) e rode os testes da seção 7.
4. Ligue a opção em um curral, como na seção 2.

Este repositório não envia nada ao repositório oficial do RuFaS; qualquer contribuição deve ser proposta pelos mantenedores ou por um fork.

## 9. Limites conhecidos

- O resultado é um **ótimo local** (condições KKT); o global não foi provado.
- Com o cardápio de 7 alimentos, vacas de exigência extrema não têm solução (cerca de 15% das vacas-dia em 365 dias, mais no fim do ano) e mantêm a ração do curral. Ampliar o cardápio resolve a maioria.
- O leite no RuFaS vem da curva de lactação, não da ração; por isso o efeito da ração individual sobre a produção não é medido.
- Os preços do exemplo são estimativas declaradas, exceto o milho (CEPEA, 19/11/2026). Use preços reais da fazenda.
- Uma simulação de 365 dias do RuFaS original pode terminar antes em algumas sementes (erro de divisão por zero em `herd_manager.py` quando a lista de alimentos do curral fica vazia). Isso acontece sem o solver e não foi alterado.
