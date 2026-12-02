"""Roda o RuFaS ORIGINAL e, a cada formulação de ração do curral de lactação, calcula também a ração individual do solver
para AS MESMAS vacas, no mesmo dia e no mesmo estado. Nada volta para a simulação (a população é a mesma por construção).
Uso: python -m experiments.sim_shadow RESULT.jsonl -- <argumentos do main.py>"""
import json, runpy, sys
from RUFAS.biophysical.animal.data_types.animal_combination import AnimalCombination
from RUFAS.biophysical.animal.individual_feeding_pen import IndividualFeedingPen
from RUFAS.biophysical.animal.nutrients.nutrition_evaluator import NutritionEvaluator
from RUFAS.biophysical.animal.nutrients.nutrition_supply_calculator import NutritionSupplyCalculator
from RUFAS.biophysical.animal.pen import Pen

result_path, args = sys.argv[1], sys.argv[3:]
orig = Pen.formulate_optimized_ration
state = {"k": 0}


def ev_of(a, supply):
    _, ev = NutritionEvaluator.evaluate_nutrition_supply(a.nutrition_requirements, supply, True)
    return {"e": float(ev.total_energy), "mp": float(ev.metabolizable_protein), "ca": float(ev.calcium),
            "p": float(ev.phosphorus), "dmi": float(supply.dry_matter)}


def shadow(self, user, feeds, *a, **k):
    orig(self, user, feeds, *a, **k)
    if self.animal_combination is not AnimalCombination.LAC_COW or not self.animals_in_pen or user or not self.ration:
        return
    price = {f.rufas_id: f.purchase_cost for f in feeds}
    pen_cost = sum(price.get(i, 0.0) * q for i, q in self.ration.items())
    cls = self.__class__
    self.__class__ = IndividualFeedingPen  # só para reutilizar o solver individual; nada é gravado nas vacas
    self.individual_mode = "individual"
    try:
        rations = self._individual_rations(feeds, "individual")
        costs, fb = dict(self.individual_costs), list(self.individual_fallbacks)
    finally:
        self.__class__ = cls
    cows = []
    for cid, an in self.animals_in_pen.items():
        stock = ev_of(an, an.nutrition_supply); stock["cost"] = pen_cost
        if cid in rations:
            sup = NutritionSupplyCalculator.calculate_nutrient_supply(
                feeds_used=feeds, ration_formulation=rations[cid], body_weight=an.body_weight,
                enteric_methane=an.enteric_methane, urinary_nitrogen=an.digestive_system.manure_excretion.urine_nitrogen)
            sol = ev_of(an, sup); sol["cost"] = float(costs[cid]); sol["fb"] = False
        else:
            sol = dict(stock); sol["fb"] = True  # sem solução: mantém a ração do curral
        cows.append({"id": int(cid), "dim": float(getattr(an, "days_in_milk", 0) or 0), "stock": stock, "solver": sol})
    state["k"] += 1
    with open(result_path, "a") as fh:
        fh.write(json.dumps({"k": state["k"], "n": len(cows), "cows": cows, "pen": {str(k): float(v) for k, v in self.ration.items()}}) + "\n")


Pen.formulate_optimized_ration = shadow
sys.argv = ["main.py"] + args
runpy.run_path("main.py", run_name="__main__")
