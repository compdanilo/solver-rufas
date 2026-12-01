"""E9: dieta do RuFaS (ração única do curral) contra a do solver (uma ração por vaca), mesmas 78 vacas, mesmos preços."""
import json
import numpy as np
from experiments.common import load, solve, LPWarmStartRationOptimizer, COMBO

D = load()
LP = LPWarmStartRationOptimizer()
feeds = D["feeds"]
ids = [f.rufas_id for f in feeds]
price = np.array([f.purchase_cost for f in feeds])
x_pen = np.array([float(D["pen_ration"].get(i, 0.0)) for i in ids])
TOL = 1e-3


def g_of(cow, x):
    r = solve(LP, D, cow)  # só para obter cfg via mesmas restrições
    return None


def constraints(cow, x):
    req = cow["req"]
    _, cfg = LP.attempt_optimization(
        nutrient_standard=D["standard"], pen_average_body_weight=cow["bw"], pen_average_enteric_methane=cow["methane"],
        pen_average_urine_nitrogen=cow["urine_n"], requirements=req, initial_dry_matter_requirement=req.dry_matter,
        initial_protein_requirement=req.metabolizable_protein, pen_available_feeds=feeds, animal_combination=COMBO)
    LP.set_constraints(cfg)
    return {c["fun"].__name__: float(c["fun"](x, *c.get("args", ()))) for c in LP._select_constraints(COMBO)}


rows = []
for c in D["cows"]:
    gp = constraints(c, x_pen)
    s = solve(LP, D, c)
    row = {"id": c["id"], "dim": float(c["dim"]), "req_dmi": float(c["req"].dry_matter),
           "pen": {"cost": float(price @ x_pen), "dmi": float(x_pen.sum()), "g": gp,
                   "viol": sorted(k for k, v in gp.items() if v < -TOL)},
           "solver": {"ok": s["success"] and s["violation"] < 1e-3, "cost": s["cost"], "dmi": float(s["x"].sum()),
                      "x": s["x"].tolist()}}
    rows.append(row)
json.dump({"ids": ids, "price": price.tolist(), "x_pen": x_pen.tolist(), "rows": rows}, open("experiments/results_e9.json", "w"))
n = len(rows)
ok = [r for r in rows if r["solver"]["ok"]]
print("vacas", n, "solver ok", len(ok))
from collections import Counter
cnt = Counter(k for r in rows for k in r["pen"]["viol"])
print("RuFaS: vacas com alguma restrição violada:", sum(1 for r in rows if r["pen"]["viol"]), cnt)
print("custo RuFaS/vaca", round(price @ x_pen, 2), "DMI", round(x_pen.sum(), 2))
print("custo solver médio (ok)", round(np.mean([r["solver"]["cost"] for r in ok]), 2),
      "custo RuFaS nas mesmas", round(price @ x_pen, 2))
print("solver: DMI médio", round(np.mean([r["solver"]["dmi"] for r in ok]), 2))
