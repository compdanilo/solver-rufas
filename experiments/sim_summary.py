"""Resume os registros da simulação (sim_shadow) para o front end e para a documentação."""
import json, os
D = "experiments/sim"
deficit = lambda c: c["e"] < -0.05 or c["mp"] != 0.0


def summarize(path):
    if not os.path.exists(path):
        return None
    rows = [json.loads(l) for l in open(path) if l.strip()]
    if not rows:
        return None
    serie, n = [], 0
    t = dict(vacas_dia=0, def_orig=0, def_solv=0, sem_solucao=0, custo_orig=0.0, custo_solv=0.0, n_ambas=0, c_orig_ambas=0.0, c_solv_ambas=0.0, mais_barata=0, n_res=0)
    for i, x in enumerate(rows):
        cs = x["cows"]; m = len(cs)
        do = sum(deficit(c["stock"]) for c in cs); ds = sum(deficit(c["solver"]) for c in cs); fb = sum(c["solver"]["fb"] for c in cs)
        serie.append(dict(k=i + 1, dia=1 + 30 * i, vacas=m, orig=100 * do / m, solver=100 * ds / m, sem_solucao=100 * fb / m,
                          custo_orig=sum(c["stock"]["cost"] for c in cs) / m, custo_solver=sum(c["solver"]["cost"] for c in cs) / m))
        for c in cs:
            s, v = c["stock"], c["solver"]
            t["vacas_dia"] += 1; t["def_orig"] += deficit(s); t["def_solv"] += deficit(v); t["sem_solucao"] += v["fb"]
            t["custo_orig"] += s["cost"]; t["custo_solv"] += v["cost"]
            if not v["fb"]:
                t["n_res"] += 1; t["mais_barata"] += v["cost"] < s["cost"] - 1e-9
                if not deficit(s):
                    t["n_ambas"] += 1; t["c_orig_ambas"] += s["cost"]; t["c_solv_ambas"] += v["cost"]
    N = t["vacas_dia"]
    tot = dict(formulacoes=len(rows), vacas_dia=N, deficit_orig=100 * t["def_orig"] / N, deficit_solver=100 * t["def_solv"] / N,
               sem_solucao=100 * t["sem_solucao"] / N, custo_orig=t["custo_orig"] / N, custo_solver=t["custo_solv"] / N,
               custo_orig_atendidas=t["c_orig_ambas"] / max(t["n_ambas"], 1), custo_solver_atendidas=t["c_solv_ambas"] / max(t["n_ambas"], 1),
               mais_barata=100 * t["mais_barata"] / max(t["n_res"], 1))
    return dict(total=tot, serie=serie)


def todos(dias=365):
    out = {}
    for f in sorted(os.listdir(D)):
        if f.startswith("sombra_") and f.endswith(f"_{dias}d.jsonl"):
            out[f[len("sombra_"):-len(f"_{dias}d.jsonl")]] = summarize(f"{D}/{f}")
    return out


if __name__ == "__main__":
    import sys
    json.dump(todos(), open(sys.argv[1] if len(sys.argv) > 1 else "frontend/sim.json", "w"), ensure_ascii=False)
