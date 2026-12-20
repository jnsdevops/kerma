import json, sys, re

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]
mk, js = tpl[:tpl.index("class ")], tpl[tpl.index("class "):]

if "kerma-skin-v2" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

def block(src_mk, marker):
    a = src_mk.index(marker)
    depth, j = 0, a
    while True:
        o = src_mk.find("<sc-if", j); c = src_mk.find("</sc-if>", j)
        if c == -1: return a, len(src_mk)
        if o != -1 and o < c: depth += 1; j = o + 6
        else:
            depth -= 1; j = c + 8
            if depth == 0: return a, j

# Le meme vocabulaire visuel que Pantry sur les trois surfaces claires qui
# portaient encore l'ancien : titres, gris, bordures au lieu d'ombres.
RULES = [
    ("color:#111110", "color:#0A2B20"),
    ("color:#A6A19A", "color:#8A9A92"),
    ("color:#6E6A65", "color:#6E7D76"),
    ("color:#8A857D", "color:#8A9A92"),
    ("box-shadow:0 1px 3px rgba(17,17,16,.05)", "border:1px solid rgba(10,43,32,.07)"),
    ("box-shadow:0 1px 2px rgba(17,17,16,.04)", "border:1px solid rgba(10,43,32,.06)"),
    ("box-shadow:0 1px 2px rgba(17,17,16,.08)", "border:1px solid rgba(10,43,32,.08)"),
    ("border:1px solid rgba(17,17,16,.07)", "border:1px solid rgba(10,43,32,.08)"),
    ("border-top:1px solid rgba(17,17,16,.055)", "border-top:1px solid rgba(10,43,32,.06)"),
    ("border-top:1px solid rgba(17,17,16,.06)", "border-top:1px solid rgba(10,43,32,.06)"),
    ("background:#F4F3EF", "background:#F4F2EC"),
    ("background:#EFEDE8", "background:#E6E3DB"),
    ("border-radius:18px", "border-radius:22px"),
    ("border-radius:16px", "border-radius:20px"),
]

total = {}
out = mk
for marker in ('<sc-if value="{{ isProfile }}"',
               '<sc-if value="{{ isShop }}"',
               '<sc-if value="{{ showDecision }}"'):
    a, b = block(out, marker)
    seg = out[a:b]
    for old, new in RULES:
        n = seg.count(old)
        if n:
            seg = seg.replace(old, new)
            total[old] = total.get(old, 0) + n
    out = out[:a] + seg + out[b:]

out = out.replace('<sc-if value="{{ isProfile }}"',
                  '<sc-if value="{{ isProfile }}" data-kerma-skin-v2="1"', 1)

tpl = out + js
open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
print("OK — remplacements :")
for k in sorted(total, key=lambda x: -total[x]):
    print("   %-48s %d" % (k[:48], total[k]))
m2 = tpl[:tpl.index("class ")]
print("   <div> %d/%d   <sc-if> %d/%d   <sc-for> %d/%d" % (
  m2.count("<div"), m2.count("</div>"), m2.count("<sc-if"), m2.count("</sc-if>"),
  m2.count("<sc-for"), m2.count("</sc-for>")))
