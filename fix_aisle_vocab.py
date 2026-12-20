import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "_metaForFn" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

E = []

# 1. La liste ne connaissait que sept rayons, la table du stock en parle
#    neuf. Sans cette union, un article range dans Snacks ou Frozen
#    disparaissait de la vue par rayon. Les rayons vides restent masques.
E.append((
"const order = ['Produce','Bakery','Meat','Dairy','Pantry','Household','Other'];",
"const order = ['Produce','Bakery','Meat','Dairy','Frozen','Dry goods',"
"'Condiments','Spices','Snacks','Beverages','Pantry','Household','Other'];"))

# 2. La table a 87 entrees vit dans renderVals ; build() est une methode et
#    ne la voyait pas. Elle reste ou elle est - la deplacer serait un gros
#    remaniement sur le chemin critique - mais la fonction est desormais
#    accessible aux deux.
E.append((
"""      return { emoji:'\\uD83D\\uDED2', tint:'#F0EEE9', aisle:'Other' };
    };""",
"""      return { emoji:'\\uD83D\\uDED2', tint:'#F0EEE9', aisle:'Other' };
    };
    this._metaForFn = _metaFor;"""))

# 3. Avant le chariot gris, on interroge la table large. Elle a repondu
#    pour l'ecran Stock depuis mardi ; la liste ne la consultait pas.
E.append((
"    const meta = skey ? this.SIMPLE[skey] : { emoji:'\U0001F6D2', aisle:'Other', tint:'#F0EEE9' };",
"""    const wide = (!skey && this._metaForFn) ? this._metaForFn(name) : null;
    const meta = skey ? this.SIMPLE[skey]
               : (wide || { emoji:'\U0001F6D2', aisle:'Other', tint:'#F0EEE9' });"""))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit")
for s in ("_metaForFn", "const wide", "'Frozen','Dry goods'", "'Beverages','Pantry'"):
    print("   %-22s %d" % (s, tpl.count(s)))
print("   <div>    %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if>  %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
print("   <sc-for> %d / %d" % (mk.count("<sc-for"), mk.count("</sc-for>")))
