import json
from pathlib import Path

p = Path(__file__).parent / "notebook" / "bank-transaction-analysis-project.ipynb"
nb = json.loads(p.read_text(encoding="utf-8"))
out = []
for i, c in enumerate(nb["cells"]):
    src = "".join(c["source"])
    preview = src[:800].replace("\n", " | ")
    out.append(f"--- cell {i} [{c['cell_type']}] ---\n{preview}\n")

Path("_cells.txt").write_text("".join(out), encoding="utf-8")
print("wrote", len(nb["cells"]), "cells")
