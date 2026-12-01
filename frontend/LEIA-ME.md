# Front end

- `index.html`: tabela com a ração ideal das 78 vacas do curral (abre direto no navegador). A seção "Vaca nova" precisa do servidor.
- `server.py`: servidor local que calcula uma vaca nova com o solver real.

Para usar a seção "Vaca nova" (na raiz do projeto, com o ambiente virtual ativo):

    pip install flask
    PYTHONPATH=. python frontend/server.py

Abra http://127.0.0.1:5000. Informe peso, dias em lactação, paridade e leite; escolha os alimentos e preços; opcionalmente digite a dieta planejada (kg de matéria seca por alimento) para conferir se ela atende às exigências.

As exigências vêm do calculador NASEM 2021 do RuFaS. Metano e nitrogênio da urina usam a média do curral capturado; peso maduro padrão 700 kg, ECC 3,0, sem gestação (informe `dia_gestacao` na API para incluir).
