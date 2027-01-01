# Atualiza o bloco de dados dentro de index.html (nomes e parâmetros dos efeitos da V1.7.0) a partir de docs/.
import json, pathlib
r = pathlib.Path(__file__).resolve().parent.parent
cats = json.loads((r / "docs/categories_v170.json").read_text(encoding="utf-8"))
mcu = json.loads((r / "docs/mcu_effects_v170.json").read_text(encoding="utf-8"))
par = {}
for t in mcu["types"]:
    for e in t["effects"]:
        par[e.get("display_name")] = [[p["name"], p.get("min", 0), p.get("max", 100), p.get("default", 50)]
                                      for p in e.get("params", []) if p.get("name")]
out = []
for _, c in sorted(cats.items(), key=lambda kv: int(kv[0])):
    fx = [[e["name"], par.get(e["name"], [])] for e in c["effects"] if e.get("name")]
    if fx:
        out.append([c["category"], fx])
import re
pg = r / "prototipo_ui/index.html"
bloco = '<script id="dados">const DADOS=' + json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";</script>"
h, n = re.subn(r'<script (?:src="dados\.js"|id="dados")>.*?</script>', lambda m: bloco, pg.read_text(encoding="utf-8"), count=1, flags=re.S)
assert n == 1, "bloco de dados não encontrado"
pg.write_text(h, encoding="utf-8")
print([(c, len(f), sum(1 for x in f if x[1])) for c, f in out])
