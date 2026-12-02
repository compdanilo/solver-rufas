from pathlib import Path

HERE = Path(__file__).parent
t = (HERE / "template.html").read_text()
sim = (HERE / "sim.json").read_text()  # gerado por: PYTHONPATH=. python -m experiments.sim_summary frontend/sim.json
(HERE / "index.html").write_text(t.replace("__DATA__", (HERE / "data.min.json").read_text()).replace("__SIM__", sim))
