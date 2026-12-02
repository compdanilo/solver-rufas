"""Monta e roda uma simulação do RuFaS com o solver, a partir do exemplo do repositório.

Gera, em ``input/solver_runs/<tag>/``, os arquivos de entrada (curral de lactação com ``individual_feeding_mode``, cardápio com
preços em reais, período, semente) e, se pedido, roda ``main.py``.

Exemplos (na raiz do repositório, com PYTHONPATH=.):
    python -m experiments.sim_inputs --dias 365 --modo individual --run     # RuFaS com o solver ligado
    python -m experiments.sim_inputs --dias 365 --modo none --run           # RuFaS original, mesmo ambiente
    python -m experiments.sim_inputs --dias 365 --sombra --run              # original + solver nas MESMAS vacas (compara)
"""
import argparse, copy, json, os, subprocess, sys
from pathlib import Path

from experiments.common import PRICES_BRL

BASE = Path("input/tmp_run")
FEED0 = Path("input/data/feed/example_Midwest_feed.json")
OUTDIR = Path("input/solver_runs")


def make_inputs(tag, dias=365, semente=42, mult=None, intervalo=30, modo="none", outdir=OUTDIR):
    """Escreve os arquivos de entrada e devolve o caminho do arquivo de tarefas (argumento -p do main.py)."""
    mult = mult or {}
    d = Path(outdir) / tag
    d.mkdir(parents=True, exist_ok=True)
    f = json.load(open(FEED0))
    for x in f["feeds"]:
        x["purchased_feed_cost"] = PRICES_BRL.get(x["feed_type"], x["purchased_feed_cost"]) * float(mult.get(x["feed_type"], 1.0))
    json.dump(f, open(d / "feed.json", "w"))
    a = json.load(open(BASE / "animal_base.json"))
    a["ration"]["formulation_interval"] = int(intervalo)
    for p in a["pen_information"]:
        if p["animal_combination"] == "LAC_COW":
            p.pop("individual_feeding_mode", None)
            if modo != "none":
                p["individual_feeding_mode"] = modo
    json.dump(a, open(d / "animal.json", "w"))
    c = json.load(open(BASE / "config.json")); c["end_date"] = f"2013:{int(dias)}"
    json.dump(c, open(d / "config.json", "w"))
    m = json.load(open(BASE / "meta_base.json"))
    m["files"]["animal"]["path"] = str(d / "animal.json"); m["files"]["feed"]["path"] = str(d / "feed.json")
    m["files"]["config"]["path"] = str(d / "config.json")
    json.dump(m, open(d / "meta.json", "w"))
    t = json.load(open(BASE / "task_base.json"))
    t["tasks"][0].update(metadata_file_path=str(d / "meta.json"), output_prefix=tag, random_seeds=[int(semente)], log_verbosity="errors")
    t["parallel_workers"] = 1
    json.dump(t, open(d / "task.json", "w"))
    tm = json.load(open(BASE / "tm_base.json")); tm["files"]["tasks"]["path"] = str(d / "task.json")
    json.dump(tm, open(d / "tm.json", "w"))
    return d / "tm.json"


def start(tag, rec, sombra=True, stderr=None, **kw):
    """Inicia a simulação em segundo plano. Com ``sombra`` roda o RuFaS original e grava, a cada formulação, o solver nas mesmas vacas."""
    modo = kw.pop("modo", "individual")
    tm = make_inputs(tag, modo="none" if sombra else modo, **kw)
    mod = "experiments.sim_shadow" if sombra else "experiments.sim_recorder"
    out = f"/tmp/solver_out/{tag}"
    os.makedirs(out, exist_ok=True)
    return subprocess.Popen([sys.executable, "-m", mod, str(rec), "--", "-g", "-s", "-c", "-v", "errors", "-o", out, "-l", out + "/logs", "-p", str(tm)],
                            env={**os.environ, "PYTHONPATH": "."}, stdout=subprocess.DEVNULL, stderr=stderr or subprocess.DEVNULL)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="exemplo"); ap.add_argument("--dias", type=int, default=365); ap.add_argument("--semente", type=int, default=42)
    ap.add_argument("--intervalo", type=int, default=30); ap.add_argument("--modo", default="individual", choices=["none", "individual", "base_concentrate"])
    ap.add_argument("--sombra", action="store_true"); ap.add_argument("--run", action="store_true")
    ap.add_argument("--preco", nargs="*", default=[], help="id=fator, ex.: 104=1.2 (silagem de gramínea +20%%)")
    a = ap.parse_args()
    mult = {int(k): float(v) for k, v in (s.split("=") for s in a.preco)}
    if a.run:
        rec = f"experiments/sim/{a.tag}.jsonl"
        os.remove(rec) if os.path.exists(rec) else None
        p = start(a.tag, rec, a.sombra, dias=a.dias, semente=a.semente, mult=mult, intervalo=a.intervalo, modo=a.modo)
        p.wait(); print("resultado em", rec)
    else:
        print(make_inputs(a.tag, a.dias, a.semente, mult, a.intervalo, "none" if a.sombra else a.modo))
