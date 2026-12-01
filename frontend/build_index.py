from pathlib import Path

HERE = Path(__file__).parent
t = (HERE / "template.html").read_text()
(HERE / "index.html").write_text(t.replace("__DATA__", (HERE / "data.min.json").read_text()))
