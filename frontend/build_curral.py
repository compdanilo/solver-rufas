"""Gera frontend/curral.html (página do curral animado) a partir do template, dos dados e de 3 exemplos já resolvidos."""
import json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import server  # noqa: E402

PRESETS = [{"peso": 650, "dim": 150, "paridade": 3, "leite": 28},
           {"peso": 700, "dim": 25, "paridade": 4, "leite": 55},
           {"peso": 620, "dim": 60, "paridade": 2, "leite": 35}]
client = server.app.test_client()
ex = [{"v": v, "r": client.post("/api/cow", json=v).get_json()} for v in PRESETS]
data = json.load(open(HERE / "data.json"))
t = (HERE / "curral_template.html").read_text()
dump = lambda o: json.dumps(o, separators=(",", ":"), ensure_ascii=False)
(HERE / "curral.html").write_text(t.replace("__DATA__", dump(data)).replace("__EX__", dump(ex)))
print("ok", len(ex), [e["r"]["ok"] for e in ex])
