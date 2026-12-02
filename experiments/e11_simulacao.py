"""E11: RuFaS original x solver no MESMO ambiente (mesmo rebanho, semente, clima, período e preços). Só muda individual_feeding_mode.
Uso: python -m experiments.e11_simulacao <dias> <worker 0|1>"""
import copy, json, os, subprocess, sys
from experiments.common import PRICES_BRL

DIAS = int(sys.argv[1]); W = int(sys.argv[2]); NW = 2
BASE = "input/tmp_run"; OUT = "experiments/sim"; INP = "input/e11"
os.makedirs(OUT, exist_ok=True); os.makedirs(INP, exist_ok=True)
feed0 = json.load(open("input/data/feed/example_Midwest_feed.json"))


def make(tag, mode, seed, mult):
    f = copy.deepcopy(feed0)
    for x in f["feeds"]:
        p = PRICES_BRL.get(x["feed_type"], x["purchased_feed_cost"])
        x["purchased_feed_cost"] = p * mult.get(x["feed_type"], 1.0)
    json.dump(f, open(f"{INP}/feed_{tag}.json", "w"))
    a = json.load(open(f"{BASE}/animal_base.json"))
    for p in a["pen_information"]:
        if p["animal_combination"] == "LAC_COW":
            if mode == "none": p.pop("individual_feeding_mode", None)
            else: p["individual_feeding_mode"] = mode
    json.dump(a, open(f"{INP}/animal_{tag}.json", "w"))
    c = json.load(open(f"{BASE}/config.json")); c["end_date"] = f"2013:{DIAS}"
    json.dump(c, open(f"{INP}/config_{tag}.json", "w"))
    m = json.load(open(f"{BASE}/meta_base.json"))
    m["files"]["animal"]["path"] = f"{INP}/animal_{tag}.json"
    m["files"]["feed"]["path"] = f"{INP}/feed_{tag}.json"
    m["files"]["config"]["path"] = f"{INP}/config_{tag}.json"
    json.dump(m, open(f"{INP}/meta_{tag}.json", "w"))
    t = json.load(open(f"{BASE}/task_base.json"))
    t["tasks"][0].update(metadata_file_path=f"{INP}/meta_{tag}.json", output_prefix=tag, random_seeds=[seed], log_verbosity="errors")
    t["parallel_workers"] = 1
    json.dump(t, open(f"{INP}/task_{tag}.json", "w"))
    tm = json.load(open(f"{BASE}/tm_base.json")); tm["files"]["tasks"]["path"] = f"{INP}/task_{tag}.json"
    json.dump(tm, open(f"{INP}/tm_{tag}.json", "w"))


# cenários: (nome, semente, multiplicadores de preço)
SC = [("base", s, {}) for s in (42, 43, 44)]
SC += [("gram_p20", 42, {104: 1.2}), ("gram-20", 42, {104: 0.8}), ("milho_p20", 42, {44: 1.2}), ("milho-20", 42, {44: 0.8}),
       ("sangue_p20", 42, {23: 1.2}), ("leg-20", 42, {110: 0.8})]
jobs = []
for name, seed, mult in SC:
    for mode in ("none", "individual"):
        jobs.append((f"{name}_s{seed}_{mode}", mode, seed, mult))
for i, (tag, mode, seed, mult) in enumerate(jobs):
    if i % NW != W: continue
    rec = f"{OUT}/{tag}_{DIAS}d.jsonl"
    if os.path.exists(rec): continue
    make(tag, mode, seed, mult)
    subprocess.run(["python", "-m", "experiments.sim_recorder", rec + ".tmp", "--", "-g", "-s", "-c", "-v", "errors",
                    "-o", f"/tmp/e11out/{tag}", "-l", f"/tmp/e11out/{tag}/logs", "-p", f"{INP}/tm_{tag}.json"],
                   env={**os.environ, "PYTHONPATH": "."}, stdout=subprocess.DEVNULL, stderr=open(f"/tmp/e11_{tag}.err", "w"))
    if os.path.exists(rec + ".tmp"): os.rename(rec + ".tmp", rec)
    print("ok", tag, flush=True)
