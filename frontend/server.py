"""Servidor local do front end: calcula as exigências do NASEM e a ração ideal de uma vaca nova.

Rodar, na raiz do repositório (com o ambiente virtual ativo):
    pip install flask
    PYTHONPATH=. python frontend/server.py        # abre em http://127.0.0.1:5000
"""
import json
import math
import threading
import time
import uuid
from dataclasses import replace
from pathlib import Path

import numpy as np
from flask import Flask, jsonify, request, send_file

from experiments import sim_inputs, sim_summary
from experiments.common import COMBO, LPWarmStartRationOptimizer, load, solve
from RUFAS.biophysical.animal.animal_module_constants import AnimalModuleConstants
from RUFAS.biophysical.animal.data_types.animal_types import AnimalType
from RUFAS.biophysical.animal.nutrients.nasem_requirements_calculator import NASEMRequirementsCalculator

HERE = Path(__file__).parent
app = Flask(__name__)
D = load()
LP = LPWarmStartRationOptimizer()
XPEN = np.array([float(D["pen_ration"].get(f.rufas_id, 0.0)) for f in D["feeds"]])  # ração única do curral (RuFaS)
NUTRIENTES = ("NASEM_net_energy_constraint", "protein_constraint_lower", "calcium_constraint", "phosphorus_constraint")
NAMES = {23: "Farelo de sangue", 44: "Milho grão moído", 50: "Silagem de milho", 104: "Silagem de gramínea",
         110: "Silagem de leguminosa", 301: "Mistura mineral", 302: "Blend da fazenda"}
CONSTRAINT_LABELS = {
    "NASEM_net_energy_constraint": ("Energia líquida", "Mcal/dia"),
    "protein_constraint_lower": ("Proteína metabolizável (mín.)", "g/dia"),
    "protein_constraint_upper": ("Proteína metabolizável (máx.)", "g/dia"),
    "calcium_constraint": ("Cálcio", "g/dia"),
    "phosphorus_constraint": ("Fósforo", "g/dia"),
    "DMI_constraint_upper": ("Consumo máximo de MS", "kg/dia"),
    "DMI_constraint_lower": ("Consumo mínimo de MS", "kg/dia"),
}


def requirements(p):
    """Exigências do NASEM 2021 pelo próprio calculador do RuFaS."""
    ref = D["pen_avg_requirements"]
    preg = p.get("dia_gestacao")
    return NASEMRequirementsCalculator.calculate_requirements(
        body_weight=p["peso"], mature_body_weight=p.get("peso_maduro", 700.0),
        day_of_pregnancy=int(preg) if preg else None, body_condition_score_5=p.get("ecc", 3.0),
        days_in_milk=int(p["dim"]), average_daily_gain_heifer=None, tissue_weight_change=0.0,
        animal_type=AnimalType.LAC_COW, parity=int(p["paridade"]), calving_interval=400,
        milk_fat=p.get("gordura", 3.7), milk_true_protein=p.get("proteina", 3.1), milk_lactose=p.get("lactose", 4.85),
        milk_production=p["leite"], housing="Barn", distance=0.0, lactating=True, ndf_percentage=35.0,
        process_based_phosphorus_requirement=float(ref.process_based_phosphorus))


def limites(req, g, total):
    """Mínimo, máximo e valor entregue de cada exigência na ração do solver (a folga mede a distância ao limite)."""
    C = AnimalModuleConstants
    pm = req["pm"]
    linhas = [
        ("Energia líquida", "Mcal/dia", req["energia_total"], None, req["energia_total"] + g["NASEM_net_energy_constraint"], 2),
        ("Proteína metabolizável", "g/dia", pm, pm * C.PROTEIN_UPPER_LIMIT_FACTOR, pm + g["protein_constraint_lower"], 0),
        ("Cálcio", "g/dia", req["ca"], None, req["ca"] + g["calcium_constraint"], 1),
        ("Fósforo", "g/dia", req["p"], None, req["p"] + g["phosphorus_constraint"], 1),
        ("FDN total", "% da MS", C.MINIMUM_RATION_NDF, C.MAXIMUM_RATION_NDF, C.MINIMUM_RATION_NDF + g["NDF_constraint_lower"], 1),
        ("FDN de forragem", "% da MS", C.MINIMUM_RATION_FORAGE_NDF, None, C.MINIMUM_RATION_FORAGE_NDF + g["forage_NDF_constraint"], 1),
        ("Gordura", "% da MS", None, C.MAXIMUM_RATION_FAT, C.MAXIMUM_RATION_FAT - g["fat_constraint"], 1),
        ("Consumo de matéria seca", "kg/dia", total - g["DMI_constraint_lower"], total + g["DMI_constraint_upper"], total, 2),
    ]
    out = []
    for nome, un, mn, mx, val, dg in linhas:
        no_limite = (mn is not None and val - mn < max(1e-3 * abs(mn), 1e-3)) or (mx is not None and mx - val < max(1e-3 * abs(mx), 1e-3))
        out.append({"nome": nome, "un": un, "min": mn, "max": mx, "val": float(val), "dg": dg, "limite": bool(no_limite)})
    return out


def g_at(cow, x, req):
    _, cfg = LP.attempt_optimization(
        nutrient_standard=D["standard"], pen_average_body_weight=cow["bw"],
        pen_average_enteric_methane=cow["methane"], pen_average_urine_nitrogen=cow["urine_n"], requirements=req,
        initial_dry_matter_requirement=req.dry_matter, initial_protein_requirement=req.metabolizable_protein,
        pen_available_feeds=cow["feeds"], animal_combination=COMBO)
    LP.set_constraints(cfg)
    return {c["fun"].__name__: float(c["fun"](x, *c.get("args", ()))) for c in LP._select_constraints(COMBO)}


@app.get("/")
def index():
    return send_file(HERE / "index.html")


@app.route("/curral.html")
@app.route("/curral")
def curral():
    return send_file(HERE / "curral.html")


@app.get("/api/menu")
def menu():
    return jsonify([{"id": f.rufas_id, "nome": NAMES.get(f.rufas_id, str(f.rufas_id)), "preco": float(f.purchase_cost)}
                    for f in D["feeds"]])


@app.post("/api/cow")
def cow():
    p = request.get_json(force=True)
    try:
        for k in ("peso", "dim", "paridade", "leite"):
            p[k] = float(p[k])
        if not (300 <= p["peso"] <= 1000 and 0 <= p["dim"] <= 700 and 1 <= p["paridade"] <= 10 and 0 <= p["leite"] <= 80):
            return jsonify(erro="Valores fora da faixa: peso 300-1000 kg, DIM 0-700, paridade 1-10, leite 0-80 kg/dia."), 400
        req = requirements(p)
    except (KeyError, ValueError, TypeError) as e:
        return jsonify(erro=f"Dados inválidos: {e}"), 400
    prices = {int(k): float(v) for k, v in (p.get("precos") or {}).items()}
    use = set(int(i) for i in p["usar"]) if p.get("usar") else None
    feeds = [replace(f, purchase_cost=prices.get(f.rufas_id, f.purchase_cost),
                     on_farm_cost=prices.get(f.rufas_id, f.on_farm_cost))
             for f in D["feeds"] if use is None or f.rufas_id in use]
    if len(feeds) < 2:
        return jsonify(erro="Escolha pelo menos 2 alimentos."), 400
    c = {"bw": p["peso"], "methane": D["pen_methane"], "urine_n": D["pen_urine_n"], "feeds": feeds}
    out = {"req": {"energia": float(req.lactation_energy), "energia_total": float(
        req.maintenance_energy + req.growth_energy + req.pregnancy_energy + req.lactation_energy + req.activity_energy),
        "pm": float(req.metabolizable_protein), "ca": float(req.calcium), "p": float(req.phosphorus),
        "ms": float(req.dry_matter)}}
    r = solve(LP, {**D, "feeds": feeds}, c, req=req)
    out["ok"] = bool(r["success"]) and r["violation"] < 1e-3
    out["feeds"] = [{"id": f.rufas_id, "nome": NAMES.get(f.rufas_id, str(f.rufas_id)), "preco": float(f.purchase_cost)}
                    for f in feeds]
    if out["ok"]:
        out.update(x=[float(v) for v in r["x"]], custo=float(r["cost"]), ativas=r["active"],
                   folgas={k: float(v) for k, v in r["g"].items()})
    if out["ok"]:
        out["limites"] = limites(out["req"], out["folgas"], sum(out["x"]))
    full = [replace(f, purchase_cost=prices.get(f.rufas_id, f.purchase_cost), on_farm_cost=prices.get(f.rufas_id, f.on_farm_cost))
            for f in D["feeds"]]
    gr = g_at({**c, "feeds": full}, XPEN, req)
    out["rufas"] = {"kg": [float(v) for v in XPEN], "nomes": [NAMES.get(f.rufas_id, str(f.rufas_id)) for f in full],
                    "total": float(XPEN.sum()), "custo": float(sum(float(f.purchase_cost) * v for f, v in zip(full, XPEN))),
                    "folgas": {k: float(gr[k]) for k in NUTRIENTES + ("DMI_constraint_upper",)}, "atende": all(gr[k] >= -1e-3 for k in NUTRIENTES)}
    plan = p.get("dieta")
    if plan:
        xp = np.array([float(plan.get(str(f.rufas_id), 0) or 0) for f in feeds])
        g = g_at(c, xp, req)
        out["dieta"] = {"kg": [float(v) for v in xp], "total": float(xp.sum()),
                        "custo": float(sum(float(f.purchase_cost) * v for f, v in zip(feeds, xp))),
                        "folgas": g, "atende": all(v >= -0.05 for v in g.values())}
    out["rotulos"] = CONSTRAINT_LABELS
    return jsonify(out)


# ---- simulação no RuFaS: o RuFaS original roda e, a cada formulação, o solver calcula a ração das mesmas vacas
JOBS = {}
PRECO_IDS = {"gramínea": 104, "milho": 44, "sangue": 23, "leguminosa": 110, "silmilho": 50}


@app.get("/api/sim/cenarios")
def sim_cenarios():
    return jsonify(sim_summary.todos())


@app.post("/api/sim/run")
def sim_run():
    p = request.get_json(force=True)
    try:
        dias, semente, intervalo = int(p.get("dias", 95)), int(p.get("semente", 42)), int(p.get("intervalo", 30))
        mult = {PRECO_IDS[k]: float(v) for k, v in (p.get("precos") or {}).items() if k in PRECO_IDS}
    except (TypeError, ValueError):
        return jsonify(erro="Parâmetros inválidos."), 400
    if not (30 <= dias <= 365 and 0 <= semente <= 9999 and intervalo in (15, 30, 60) and all(0.5 <= v <= 2.0 for v in mult.values())):
        return jsonify(erro="Use 30 a 365 dias, semente de 0 a 9999, intervalo de 15, 30 ou 60 dias e preços entre 50% e 200%."), 400
    if any(j["proc"].poll() is None for j in JOBS.values()):
        return jsonify(erro="Já existe uma simulação em andamento. Aguarde terminar."), 409
    jid = uuid.uuid4().hex[:8]
    rec = Path("/tmp/solver_out") / f"web_{jid}.jsonl"
    rec.parent.mkdir(parents=True, exist_ok=True)
    err = open(rec.with_suffix(".err"), "w")
    proc = sim_inputs.start(f"web_{jid}", rec, True, stderr=err, dias=dias, semente=semente, mult=mult, intervalo=intervalo)
    JOBS[jid] = {"proc": proc, "rec": rec, "forms": math.ceil(dias / intervalo), "t0": time.time(), "dias": dias}
    return jsonify(id=jid, formulacoes=JOBS[jid]["forms"])


@app.get("/api/sim/status/<jid>")
def sim_status(jid):
    j = JOBS.get(jid)
    if not j:
        return jsonify(erro="Simulação não encontrada."), 404
    rc = j["proc"].poll()
    res = sim_summary.summarize(str(j["rec"]))
    out = {"estado": "rodando" if rc is None else ("pronta" if rc == 0 or res else "erro"), "formulacoes": j["forms"],
           "feitas": len(res["serie"]) if res else 0, "segundos": round(time.time() - j["t0"]), "resultado": res}
    if out["estado"] == "erro":
        out["erro"] = "A simulação terminou com erro antes de registrar resultados."
    elif rc is not None and res and len(res["serie"]) < j["forms"]:
        out["aviso"] = "O RuFaS encerrou antes do fim do período (erro do próprio simulador); o resultado cobre só as formulações feitas."
    return jsonify(out)


if __name__ == "__main__":
    app.run(debug=False, threaded=True)
