import json, sys, re

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "_metaFor est desormais declare AVANT" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

A_START = "    const _AISLE_TINT = { 'Produce':'#E7F2E0', 'Dairy & eggs':'#EAF2F8',"
A_END   = "    this._metaForFn = _metaFor;"
TARGET  = "    const _resolveMeta = (i) => {"

for lab, s in (("debut", A_START), ("fin", A_END), ("cible", TARGET)):
    if tpl.count(s) != 1:
        print("ERREUR: %s trouve %d fois - RIEN MODIFIE" % (lab, tpl.count(s))); sys.exit(1)

a = tpl.index(A_START)
b = tpl.index(A_END, a) + len(A_END)
t = tpl.index(TARGET)
if not (t < a):
    print("ERREUR: la cible n'est pas avant le bloc - RIEN MODIFIE"); sys.exit(1)

blk = tpl[a:b]
# on retire le bloc de sa place actuelle, puis on le repose avant _resolveMeta
rest = tpl[:a].rstrip(" ") + tpl[b:].lstrip("\n")
t2 = rest.index(TARGET)

NOTE = ("    // _metaFor est desormais declare AVANT _resolveMeta.\n"
        "    // Il vivait 18 000 caracteres plus bas : _resolveMeta l'appelait\n"
        "    // depuis items.map(), execute immediatement, donc avant son\n"
        "    // initialisation. ReferenceError de zone morte temporelle, avalee\n"
        "    // par le try/catch de renderVals, ecran blanc. Visible seulement\n"
        "    // quand un article porte aisle 'Other' - les autres sortent avant.\n")

out = rest[:t2] + blk.strip("\n") + "\n\n" + NOTE + rest[t2:]

open(P, "w", encoding="utf-8").write(head + json.dumps(out).replace("/", "\\/") + tail)

js = out[out.index("class "):]
m = re.search(r"\n  renderVals\(\)\s*\{", js)
bd = js[m.start():m.start()+200000]
print("OK — nouvelles positions dans renderVals :")
for n in ["const _AISLE_TINT", "const _META_RAW", "const _metaFor",
          "this._metaForFn", "const _resolveMeta", "items.map(_resolveMeta)"]:
    print("   %-26s %d" % (n, bd.find(n)))
