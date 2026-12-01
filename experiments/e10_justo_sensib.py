"""E10: (a) comparação em populações iguais e com o mesmo algoritmo; (b) análise de sensibilidade (preços, exigências).
Uso: python -m experiments.e10_justo_sensib comp | sens"""
import json, sys
from dataclasses import replace, fields
import numpy as np
from experiments.common import load, solve, LPWarmStartRationOptimizer, COMBO

D = load(); LP = LPWarmStartRationOptimizer(); feeds = D["feeds"]
ids = [f.rufas_id for f in feeds]; price = np.array([f.purchase_cost for f in feeds])
x_pen = np.array([float(D["pen_ration"].get(i, 0.0)) for i in ids]); TOL = 1e-3
NUT = ["NASEM_net_energy_constraint", "protein_constraint_lower", "calcium_constraint", "phosphorus_constraint"]


def gfun(cow, x, req=None):
    s = solve(LP, D, cow, req=req)  # só para montar cfg das restrições
    g = {}
    req = req or cow["req"]
    _, cfg = LP.attempt_optimization(nutrient_standard=D["standard"], pen_average_body_weight=cow["bw"],
        pen_average_enteric_methane=cow["methane"], pen_average_urine_nitrogen=cow["urine_n"], requirements=req,
        initial_dry_matter_requirement=req.dry_matter, initial_protein_requirement=req.metabolizable_protein,
        pen_available_feeds=feeds, animal_combination=COMBO)
    LP.set_constraints(cfg)
    return {c["fun"].__name__: float(c["fun"](x, *c.get("args", ()))) for c in LP._select_constraints(COMBO)}


def scale_req(req, fe, fp):
    kw = {k: getattr(req, k) * fe for k in ["maintenance_energy", "growth_energy", "pregnancy_energy", "lactation_energy", "activity_energy"]}
    kw["metabolizable_protein"] = req.metabolizable_protein * fp
    return replace(req, **kw)


def comp():
    cows = D["cows"]
    # ração única otimizada pelo MESMO solver, com a exigência média do curral
    mean = {}
    for f in fields(cows[0]["req"]):
        v = [getattr(c["req"], f.name) for c in cows]
        if isinstance(v[0], (int, float, np.floating)): mean[f.name] = float(np.mean(v))
    req_m = replace(cows[0]["req"], **mean)
    cm = dict(cows[0]); cm.update(bw=float(np.mean([c["bw"] for c in cows])), methane=float(np.mean([c["methane"] for c in cows])),
                                  urine_n=float(np.mean([c["urine_n"] for c in cows])), req=req_m)
    sm = solve(LP, D, cm)
    x_avg = sm["x"]
    rows = []
    for c in cows:
        s = solve(LP, D, c); ok = s["success"] and s["violation"] < TOL
        xs = s["x"] if ok else x_pen
        rows.append({"id": c["id"], "ok": bool(ok), "cost_ind": float(price @ xs),
                     "g_pen": gfun(c, x_pen), "g_avg": gfun(c, x_avg), "g_ind": gfun(c, xs)})
    json.dump({"ids": ids, "price": price.tolist(), "x_pen": x_pen.tolist(), "x_avg": x_avg.tolist(),
               "avg_ok": bool(sm["success"]), "rows": rows}, open("experiments/results_e10_comp.json", "w"))


def sens():
    cows = D["cows"]; out = {}
    def run(tag, fds=None, fe=1.0, fp=1.0):
        res = []
        for c in cows:
            req = scale_req(c["req"], fe, fp) if (fe != 1 or fp != 1) else None
            s = solve(LP, D, c, feeds=fds, req=req)
            ok = s["success"] and s["violation"] < TOL
            res.append({"id": c["id"], "ok": bool(ok), "cost": s["cost"], "x": s["x"].tolist()})
        out[tag] = res
        json.dump(out, open("experiments/results_e10_sens.json", "w")); print(tag, flush=True)
    run("base")
    for j, f in enumerate(feeds):
        for m in (0.8, 1.2):
            fds = [replace(g, purchase_cost=g.purchase_cost * (m if i == j else 1), on_farm_cost=g.on_farm_cost * (m if i == j else 1)) for i, g in enumerate(feeds)]
            run(f"preco_{f.rufas_id}_{m}", fds=fds)
    for m in (0.9, 1.1):
        run(f"energia_{m}", fe=m); run(f"proteina_{m}", fp=m)


{"comp": comp, "sens": sens}[sys.argv[1]]()
