"""Simulações completas separadas (original x solver realimentando o rebanho): compara só as vacas presentes nos dois."""
import json, os
D = "experiments/sim"
d = lambda c: c["e"] < -0.05 or c["mp"] != 0.0
L = lambda t: [json.loads(l) for l in open(f"{D}/{t}_365d.jsonl")] if os.path.exists(f"{D}/{t}_365d.jsonl") else None
for sc in ["base_s42", "base_s44", "gram-20_s42", "gram_p20_s42", "milho-20_s42", "milho_p20_s42", "leg-20_s42", "sangue_p20_s42"]:
    a, b = L(f"{sc}_none"), L(f"{sc}_individual")
    if not (a and b): continue
    n = tot = da = db = 0; ca = cb = 0.0
    for ra, rb in zip(a, b):
        A = {c["id"]: c for c in ra["cows"]}; B = {c["id"]: c for c in rb["cows"]}
        com = set(A) & set(B); n += len(com); tot += len(A)
        for i in com: da += d(A[i]); db += d(B[i]); ca += A[i]["cost"]; cb += B[i]["cost"]
    print(sc, "vacas-dia comuns", n, "de", tot, f"déficit {100*da/n:.1f}% vs {100*db/n:.1f}%  custo {ca/n:.2f} vs {cb/n:.2f}")
