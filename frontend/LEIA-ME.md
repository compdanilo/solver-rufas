# Front end

- `index.html`: página única (abre direto no navegador, com os resultados já calculados): curral comparativo, calculadora de vaca nova, simulação no RuFaS, tabela do curral e detalhe de cada vaca.
- `curral.html`: curral comparativo animado (também aparece dentro do `index.html` e em `/curral`).
- `server.py`: servidor local. Calcula uma vaca nova com o solver real e **roda simulações do RuFaS** pelo botão da seção "Simulação no RuFaS".
- `template.html`, `curral_template.html` e `build_index.py`, `build_curral.py`: fontes. Depois de editar o template: `python frontend/build_index.py`.
- `data.json`, `sim.json`: dados embutidos na página (curral capturado e resumo das simulações de 365 dias).

Para usar as partes que precisam do servidor (na raiz do projeto, com o ambiente virtual ativo):

    pip install -e . flask
    PYTHONPATH=. python frontend/server.py

Abra http://127.0.0.1:5000.

**Vaca nova.** Informe peso, dias em lactação, paridade e leite; escolha os alimentos e preços; opcionalmente digite a dieta planejada (kg de matéria seca por alimento) para conferir se ela atende. As exigências vêm do calculador NASEM 2021 do RuFaS. Metano e nitrogênio da urina usam a média do curral capturado; peso maduro 700 kg, ECC 3,0, sem gestação (informe `dia_gestacao` na API para incluir).

**Simulação no RuFaS.** Escolha dias (30 a 365), semente, intervalo de formulação (15, 30 ou 60 dias) e preços relativos da gramínea, do milho e da leguminosa. O servidor roda o RuFaS original e, a cada formulação, calcula a ração do solver para as mesmas vacas no mesmo estado (mesmo procedimento de `experiments/e12_sombra.py`). Uma simulação por vez; 365 dias levam alguns minutos. API: `POST /api/sim/run`, `GET /api/sim/status/<id>`, `GET /api/sim/cenarios`.

Para regenerar os dados embutidos: `PYTHONPATH=. python -m experiments.sim_summary frontend/sim.json && python frontend/build_index.py`.
