"""E12: comparação no MESMO ambiente. Uma simulação do RuFaS original; a cada formulação, o solver individual é calculado para as
mesmas vacas no mesmo estado (sim_shadow). Cenários = sementes, preços e intervalo de formulação (sensibilidade).
Uso: python -m experiments.e12_sombra <dias> <worker 0|1>"""
import copy, json, os, subprocess, sys
from experiments.common import PRICES_BRL

DIAS = int(sys.argv[1]); W = int(sys.argv[2]); NW = 2
BASE = "input/tmp_run"; OUT = "experiments/sim"; INP = "input/e12"
os.makedirs(OUT, exist_ok=True); os.makedirs(INP, exist_ok=True); os.makedirs("/tmp/e12out", exist_ok=True)
feed0 = json.load(open("input/data/feed/example_Midwest_feed.json"))


def make(tag, seed, mult, interval):
    f = copy.deepcopy(feed0)
    for x in f["feeds"]:
        x["purchased_feed_cost"] = PRICES_BRL.get(x["feed_type"], x["purchased_feed_cost"]) * mult.get(x["feed_type"], 1.0)
    json.dump(f, open(f"{INP}/feed_{tag}.json", "w"))
    a = json.load(open(f"{BASE}/animal_base.json")); a["ration"]["formulation_interval"] = interval
    json.dump(a, open(f"{INP}/animal_{tag}.json", "w"))
    c = json.load(open(f"{BASE}/config.json")); c["end_date"] = f"2013:{DIAS}"
    json.dump(c, open(f"{INP}/config_{tag}.json", "w"))
    m = json.load(open(f"{BASE}/meta_base.json"))
    m["files"]["animal"]["path"] = f"{INP}/animal_{tag}.json"; m["files"]["feed"]["path"] = f"{INP}/feed_{tag}.json"
    m["files"]["config"]["path"] = f"{INP}/config_{tag}.json"
    json.dump(m, open(f"{INP}/meta_{tag}.json", "w"))
    t = json.load(open(f"{BASE}/task_base.json"))
    t["tasks"][0].update(metadata_file_path=f"{INP}/meta_{tag}.json", output_prefix=tag, random_seeds=[seed], log_verbosity="errors")
    t["parallel_workers"] = 1
    json.dump(t, open(f"{INP}/task_{tag}.json", "w"))
    tm = json.load(open(f"{BASE}/tm_base.json")); tm["files"]["tasks"]["path"] = f"{INP}/task_{tag}.json"
    json.dump(tm, open(f"{INP}/tm_{tag}.json", "w"))


SC = [(f"base_s{s}", s, {}, 30) for s in (42, 43, 44, 45, 46)]
for nome, fid in (("gram", 104), ("milho", 44), ("sangue", 23), ("leg", 110), ("silmilho", 50)):
    SC += [(f"{nome}_p20", 42, {fid: 1.2}, 30), (f"{nome}_m20", 42, {fid: 0.8}, 30)]
SC += [("int15", 42, {}, 15), ("int60", 42, {}, 60)]
for i, (tag, seed, mult, interval) in enumerate(SC):
    if i % NW != W: continue
    rec = f"{OUT}/sombra_{tag}_{DIAS}d.jsonl"
    if os.path.exists(rec): continue
    make(tag, seed, mult, interval)
    subprocess.run(["python", "-m", "experiments.sim_shadow", rec + ".tmp", "--", "-g", "-s", "-c", "-v", "errors",
                    "-o", f"/tmp/e12out/{tag}", "-l", f"/tmp/e12out/{tag}/logs", "-p", f"{INP}/tm_{tag}.json"],
                   env={**os.environ, "PYTHONPATH": "."}, stdout=subprocess.DEVNULL, stderr=open(f"/tmp/e12_{tag}.err", "w"))
    if os.path.exists(rec + ".tmp"): os.rename(rec + ".tmp", rec)
    print("ok", tag, flush=True)
