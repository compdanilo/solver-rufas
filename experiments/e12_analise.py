import json, glob, os, sys
import numpy as np
D = "experiments/sim"
def d(c): return c["e"] < -0.05 or c["mp"] != 0.0
def load(tag, dias=365):
    p = f"{D}/sombra_{tag}_{dias}d.jsonl"
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else None
def summ(tag):
    r = load(tag)
    if not r: return None
    n = ds = dv = fb = 0; cs = cv = 0.0; both = 0; cs_b = cv_b = 0.0; cheaper = 0; srv = 0; csrv = cssrv = 0.0
    over_s = over_v = 0
    for x in r:
        for c in x["cows"]:
            s, v = c["stock"], c["solver"]
            n += 1; ds += d(s); dv += d(v); fb += v["fb"]; cs += s["cost"]; cv += v["cost"]
            if not v["fb"]:
                srv += 1; csrv += s["cost"]; cssrv += v["cost"]; cheaper += v["cost"] < s["cost"] - 1e-9
            if not d(s) and not v["fb"]:
                both += 1; cs_b += s["cost"]; cv_b += v["cost"]
    return dict(tag=tag, k=len(r), vacas_dia=n, def_orig=ds, def_solv=dv, pct_orig=100 * ds / n, pct_solv=100 * dv / n,
                fb=fb, cost_orig=cs / n, cost_solv=cv / n, n_solv=srv, cost_orig_srv=csrv / max(srv, 1), cost_solv_srv=cssrv / max(srv, 1),
                n_both=both, cost_orig_both=cs_b / max(both, 1), cost_solv_both=cv_b / max(both, 1), cheaper=100 * cheaper / max(srv, 1))
if __name__ == "__main__":
    for t in sys.argv[1:]:
        s = summ(t)
        if s: print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items()})
