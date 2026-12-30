"""Frontend checks 3 and 4: <div> balance and node --check on the JS block.

Usage, from the frontend repository root:
    python3 check_front.py [index.html]
Exit code 1 on any failure.
"""
import json
import re
import subprocess
import sys
import tempfile

path = sys.argv[1] if len(sys.argv) > 1 else "index.html"
line = next(l for l in open(path, encoding="utf-8").read().split("\n")
            if l.strip().startswith('"<!DOCTYPE')).strip()
tpl = json.loads(line[: line.rfind('"') + 1])

ok = True
opened, closed = len(re.findall(r"<div", tpl)), len(re.findall(r"</div>", tpl))
print(("PASS" if opened == closed else "FAIL") + f" <div> balance: {opened} open / {closed} closed")
ok &= opened == closed

scripts = [m.group(1) for m in re.finditer(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", tpl, re.S)]
js = max(scripts, key=len) if scripts else ""
with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
    f.write(js)
r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
print(("PASS" if r.returncode == 0 else "FAIL") + f" node --check on JS block ({len(js)} chars)")
if r.returncode:
    print(r.stderr[:600])
ok &= r.returncode == 0

# Le moteur x-dc n'accepte sur ses balises que les attributs qu'il connait.
# Un attribut en trop sur un <sc-if> fait echouer tout le rendu, et la page
# reste blanche. Le 20/12, check_render.js a laisse passer exactement ca :
# il approxime le moteur, il ne l'execute pas.
ALLOWED = {"sc-if": {"value", "hint-placeholder-val"},
           "sc-for": {"list", "as", "hint-placeholder-count"}}
strays = []
for m in re.finditer(r"<(sc-if|sc-for)\b([^>]*)>", tpl):
    tag = m.group(1)
    for am in re.finditer(r'\s([a-zA-Z][a-zA-Z0-9-]*)=', m.group(2)):
        if am.group(1) not in ALLOWED[tag]:
            strays.append((tag, am.group(1)))
    if tag == "sc-if" and " value=" not in m.group(2):
        strays.append((tag, "<sans value>"))
    if tag == "sc-for" and " list=" not in m.group(2):
        strays.append((tag, "<sans list>"))
n_if = len(re.findall(r"<sc-if\b", tpl))
n_for = len(re.findall(r"<sc-for\b", tpl))
print(("PASS" if not strays else "FAIL")
      + f" attributs des balises moteur ({n_if} sc-if, {n_for} sc-for)")
for t, a in strays[:10]:
    print(f"       <{t}> porte un attribut inconnu : {a}")
ok &= not strays

# Le controle <div> ne voyait qu'une balise. Un balayage de chaines peut
# deseequilibrer n'importe quelle autre — et le moteur, lui, construit un
# arbre : une imbrication fausse et c'est toute la page qui ne rend plus.
VOID = {"area","base","br","col","embed","hr","img","input","link","meta",
        "param","source","track","wbr"}
stack, errs = [], []
for m in re.finditer(r"<(/?)([a-zA-Z][a-zA-Z0-9-]*)\b[^>]*?(/?)>", tpl):
    closing, name, selfclose = m.group(1), m.group(2).lower(), m.group(3)
    if name in VOID or selfclose:
        continue
    if not closing:
        stack.append((name, m.start()))
    else:
        if not stack:
            errs.append(f"</{name}> sans ouverture (offset {m.start()})")
        elif stack[-1][0] != name:
            errs.append(f"</{name}> ferme <{stack[-1][0]}> ouvert a {stack[-1][1]}")
            stack.pop()
        else:
            stack.pop()
for name, pos in stack[-5:]:
    errs.append(f"<{name}> jamais ferme (offset {pos})")
print(("PASS" if not errs else "FAIL") + f" imbrication de toutes les balises")
for e in errs[:8]:
    print("       " + e)
ok &= not errs

# ── Un plan appartient a son canal ──────────────────────────────────
#
# Le 29/12 : optimiser en magasin, changer d'avis, commander en ligne,
# scanner le ticket -> la reconciliation comparait le ticket d'une
# commande EN LIGNE au plan d'une course EN MAGASIN. storeComparison
# n'etait jamais efface par chooseOnline.
#
# Meme origine que l'asyncio, que _priced_only et que brand_policy jamais
# transmis : un etat pose d'un cote et jamais nettoye de l'autre. Aucun
# test ne parcourait deux chemins de suite, parce que chaque moitie est
# correcte separement.
#
# Ce controle ne verifie pas un comportement, il verifie une STRUCTURE :
# que les deux chemins passent par la meme remise a zero. C'est ce qui
# attrape « j'ai ajoute un etat de canal et oublie l'autre chemin ».
errs = []
if "_CHANNEL_STATE" not in tpl:
    errs.append("_CHANNEL_STATE a disparu : plus rien ne definit ce qui "
                "appartient au plan")
for chemin in ("chooseInstore", "chooseOnline"):
    m = re.search(re.escape(chemin) + r"\s*=\s*async[^{]*\{(.{0,400})",
                  tpl, re.S)
    if not m:
        errs.append(f"{chemin} introuvable")
    elif "_startPlan(" not in m.group(1):
        errs.append(f"{chemin} ne passe pas par _startPlan : l'etat du "
                    f"canal precedent survivra")

# Ce qui appartient au BESOIN ne doit jamais entrer dans la remise a
# zero. Le foyer change de maniere de faire ses courses, pas d'avis sur
# ses besoins : effacer sa liste ou ses preferences serait pire que le
# bug qu'on corrige.
m = re.search(r"_CHANNEL_STATE\s*=\s*\{(.*?)\n  \};", tpl, re.S)
if m:
    for besoin in ("items:", "flexPolicy:", "shapes:", "refusals:",
                   "chat:", "stock:"):
        if besoin in m.group(1):
            errs.append(f"{besoin} est dans _CHANNEL_STATE : un changement "
                        f"de canal effacerait ce qui appartient au besoin")
print(("PASS" if not errs else "FAIL") + " un plan appartient a son canal")
for e in errs[:6]:
    print("       " + e)
ok &= not errs

sys.exit(0 if ok else 1)
