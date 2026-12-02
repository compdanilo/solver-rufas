# Solver de ração diária de melhor custo-benefício para uma vaca leiteira (NASEM 2021) integrado ao RuFaS

Trabalho de Pesquisa Operacional. Danilo Martins Compasso e Keity Moraes, Sistemas de Informação, IFG Goiânia.

Dada uma vaca (peso, dias em lactação, paridade, leite) e um cardápio com preços, o solver calcula os kg de cada alimento por dia na ração de melhor custo-benefício: a mais barata entre as que atendem todas as exigências do NASEM 2021. É um problema de programação não linear com variáveis contínuas, resolvido em dois estágios (PL sequencial com região de confiança, depois SLSQP). A ração satisfaz as condições KKT, ou seja, é um ótimo local. O ótimo global não foi provado.

![Déficit de vacas ao longo do ano: RuFaS original vs solver](docs/img/grafico_deficit_no_tempo.png)

## Como rodar

Requer Python 3.12 ou 3.13. Este repositório é o RuFaS completo com o solver já integrado, então não precisa clonar mais nada.

```bash
git clone https://github.com/compdanilo/solver-rufas
cd solver-rufas
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e . flask
PYTHONPATH=. python frontend/server.py
```

No Windows (PowerShell), use `$env:PYTHONPATH="."; python frontend/server.py`.

Abra http://127.0.0.1:5000. Em `/` ficam o curral comparativo, a calculadora de vaca nova, a simulação no RuFaS (botão para rodar de 30 a 365 dias) e a tabela das 78 vacas; o curral comparativo também abre em `/curral`. A calculadora e a simulação usam o solver real; sem o servidor, só os resultados já calculados abrem.

Para ligar o solver em uma simulação, acrescente `"individual_feeding_mode": "individual"` ao curral de lactação (padrão `none` mantém o RuFaS original). Passo a passo em `docs/INTEGRACAO.md`; para refazer os experimentos, veja `docs/DOCUMENTACAO.md`.

## O que é novo em relação ao RuFaS original
- `RUFAS/biophysical/animal/ration/`: `LPWarmStartRationOptimizer` (subclasse de `RationOptimizer`) e o planejamento de ração individual. Cada curral tem `individual_feeding_mode`: `none` (padrão), `individual` ou `base_concentrate`.
- `RUFAS/biophysical/animal/individual_feeding_pen.py`: `IndividualFeedingPen`, que estende `Pen`.
- `tests/`: testes das classes novas.
- `experiments/`: captura do curral (dia 30, 78 vacas) e experimentos de validação.
- `frontend/`: curral animado, calculadora de vaca nova, simulação no RuFaS e tabela do curral.
- `docs/DOCUMENTACAO.md`: modelo, método, validação, comparação no mesmo ambiente e sensibilidade.
- `docs/INTEGRACAO.md`: como ligar o solver no RuFaS, o que mudou no código e como levar para outro clone.
- `docs/DADOS.md`: dados gerados e como foram produzidos.

O README do RuFaS original está em `README_RuFaS.md`. O código do RuFaS segue a licença original (`COPYING.txt`, `COPYING.LESSER.txt`).

Os preços são estimativas declaradas, exceto o milho (CEPEA, 19/11/2026) e o farelo de soja do cardápio ampliado (Agrolink, 24/11/2026).
