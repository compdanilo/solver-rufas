"""Roda o RuFaS (main.py) e grava, a cada formulação de ração do curral de lactação, os MESMOS indicadores nos dois modos.
Uso: python -m experiments.sim_recorder RESULT.jsonl -- <argumentos do main.py>"""
import json
import runpy
import sys

import numpy as np

from RUFAS.biophysical.animal.data_types.animal_combination import AnimalCombination
from RUFAS.biophysical.animal.individual_feeding_pen import IndividualFeedingPen
from RUFAS.biophysical.animal.nutrients.nutrition_evaluator import NutritionEvaluator
from RUFAS.biophysical.animal.pen import Pen

result_path, args = sys.argv[1], sys.argv[3:]
orig_pen, orig_ind = Pen.formulate_optimized_ration, IndividualFeedingPen.formulate_optimized_ration
state = {"n": 0}


def record(self, feeds):
    if self.animal_combination is not AnimalCombination.LAC_COW or not self.animals_in_pen:
        return
    price = {f.rufas_id: f.purchase_cost for f in feeds}
    pen_cost = sum(price.get(i, 0.0) * q for i, q in self.ration.items())
    indiv = getattr(self, "individual_costs", {})
    cows = []
    for cid, a in self.animals_in_pen.items():
        _, ev = NutritionEvaluator.evaluate_nutrition_supply(a.nutrition_requirements, a.nutrition_supply, True)
        sup = a.nutrition_supply
        # custo da ração que a vaca de fato recebe (a do curral, ou a individual quando existe)
        cost = indiv.get(cid, pen_cost)
        cows.append({"id": int(cid), "e": float(ev.total_energy), "mp": float(ev.metabolizable_protein),
                     "ca": float(ev.calcium), "p": float(ev.phosphorus), "dmi": float(sup.dry_matter), "cost": float(cost),
                     "dim": float(getattr(a, "days_in_milk", 0) or 0)})
    state["n"] += 1
    rec = {"k": state["n"], "n_cows": len(cows), "cows": cows,
           "ration_pen": {str(k): float(v) for k, v in self.ration.items()}}
    if hasattr(self, "individual_feeding_report"):
        rec["report"] = self.individual_feeding_report()
    with open(result_path, "a") as fh:
        fh.write(json.dumps(rec) + "\n")


def wrap(fn, skip_if_sub):
    def w(self, user, feeds, *a, **k):
        fn(self, user, feeds, *a, **k)
        if skip_if_sub and isinstance(self, IndividualFeedingPen):
            return
        record(self, feeds)
    return w


IndividualFeedingPen.formulate_optimized_ration = wrap(orig_ind, False)
Pen.formulate_optimized_ration = wrap(orig_pen, True)
sys.argv = ["main.py"] + args
runpy.run_path("main.py", run_name="__main__")
