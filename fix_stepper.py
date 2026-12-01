"""KERMA — le stepper sort du bouton, et passe sur toutes les lignes.

LE DEFAUT, PROUVE DANS LA SOURCE DU MOTEUR.

La ligne d'article est un seul `<button onclick="{{ it.open }}">`, et le
stepper de quantite est trois `<span onclick>` **a l'interieur** de ce bouton.

Dans le moteur x-dc (lisible : il est dans index.html, en base64 gzip sous
le bloc __bundler/manifest) :

  1. collectProps mappe l'attribut `onclick` vers la propriete React
     `onClick`, via la table EVENT_MAP ;
  2. le gestionnaire est passe tel quel — propGetters.push([key,
     compileAttr(value)]) — sans aucun enrobage ;
  3. React fait remonter onClick dans l'arbre ;
  4. `stopPropagation` apparait ZERO fois dans les 58 Ko du moteur, et zero
     fois dans index.html.

Donc toucher `−` ou `+` declenche setQty **puis** openItem : la quantite
change, et la fiche de l'article s'ouvre par-dessus. C'est en production
aujourd'hui sur chaque article vendu a la livre.

C'est pour cela que le stepper ne pouvait pas etre etendu aux articles
comptes en l'etat : ce serait multiplier le defaut par le nombre de lignes.

LE CORRECTIF, STRUCTUREL.

La ligne devient un conteneur. Le bouton qui ouvre la fiche ne couvre plus
que la zone gauche — vignette, nom, rayon. Le stepper devient son **frere**,
plus son descendant. Un second bouton porte le chevron, a droite, pour que
la fleche reste une vraie cible.

La propagation cesse d'etre une question : il n'y a plus rien a remonter.
C'est la seule facon de fermer la classe entiere — tant que des `onclick`
seront imbriques, d'autres cas apparaitront.

CE QUE CELA PERMET : LE STEPPER SUR TOUTES LES LIGNES.

Les deux branches conditionnelles disparaissent. Avant, `isWeighed` donnait
le stepper et `isCounted` un libelle gris : « Sourdough bread » affichait
« ×1 » sans moyen de changer la quantite depuis l'accueil — il fallait ouvrir
la fiche, et donc traverser un ecran pour ajouter un pain.

Le libelle perd son `×` : entre un `−` et un `+`, un nombre nu se lit mieux.
Les unites au poids gardent le leur — « 2 lb ».

Et quand la quantite est au plancher, `setQty` ne peut plus descendre
(`Math.max(step, next)`). Le `−` est alors grise : un bouton qui ne fait rien
ne doit pas avoir l'air actif.

CE QUE CELA COUTE, ET CE QUI A ETE RENDU.

Un stepper occupe plus de place qu'un « ×1 ». Au premier rendu, « Chicken
breast » et « Sourdough bread » etaient tronques alors qu'ils ne l'etaient
pas avant. L'ecart entre les elements passe donc de 5 a 4 px et le libelle
central de 40 a 26 px : vingt pixels rendus au nom de l'article. « Chicken
breast » tient de nouveau en entier. Les noms tres longs — « Tomatoes on the
vine » — restent tronques ; c'est le prix d'un stepper sur chaque ligne, et
il vaut la peine d'etre paye.

NOTE. `button` n'a pas de remise a zero du remplissage dans la feuille de
style globale — seulement `border:none;background:none`. Les deux boutons
portent donc `padding:0` explicitement, sinon le navigateur ajoute le sien et
la ligne se decale.

    python3 fix_stepper.py index.html
Rien n'est ecrit si une seule ancre manque.
"""
import json
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "index.html"
lines = open(path, encoding="utf-8").readlines()
idx = next(i for i, l in enumerate(lines) if l.strip().startswith('"<!DOCTYPE'))
tpl, _ = json.JSONDecoder().raw_decode(lines[idx].strip())
orig = tpl


def die(msg):
    sys.exit("ERREUR: " + msg + " - RIEN MODIFIE")


def swap(txt, old, new, label):
    if txt.count(old) != 1:
        die("%s trouve %d fois" % (label, txt.count(old)))
    return txt.replace(old, new, 1)


# --- 1. mkRow : un libelle de stepper, et un moins grise au plancher ---
tpl = swap(tpl,
           "        qtyLabel: (i.unit === 'lb') ? (i.qty + ' lb') : ('\u00d7' + i.qty),\n"
           "        isWeighed: i.unit === 'lb',\n"
           "        isCounted: i.unit !== 'lb',\n",
           "        // Entre un moins et un plus, un nombre nu se lit mieux qu'un\n"
           "        // \u00d71. Les unites au poids gardent la leur.\n"
           "        qtyLabel: (i.unit === 'lb') ? (i.qty + ' lb') : String(i.qty),\n"
           "        // Au plancher, setQty ne peut plus descendre : le moins est\n"
           "        // grise pour ne pas promettre une action qui n'arrivera pas.\n"
           "        minusColor: ((Number(i.qty)||1) <= (i.step||1)) ? '#CFC9C1' : '#4A463F',\n",
           "cles de quantite dans mkRow")

# --- 2. la ligne : le stepper devient frere du bouton, plus descendant ---
OLD_ROW = (
    '              <button onclick="{{ it.open }}" style="display:flex;align-items:center;'
    'gap:13px;padding:12px 14px;width:100%;text-align:left;'
    'border-top:1px solid rgba(17,17,16,.055)">\n'
    '                <div style="width:44px;height:44px;border-radius:12px;'
    'background:{{ it.tint }};display:flex;align-items:center;justify-content:center;'
    'font-size:22px;flex:none">{{ it.emoji }}</div>\n'
    '                <div style="flex:1;min-width:0">\n'
    '                  <div style="font-size:16px;font-weight:600;color:#111110;'
    'letter-spacing:-.3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">'
    '{{ it.name }}</div>\n'
    '                  <div style="font-size:12.5px;font-weight:{{ it.subWeight }};'
    'color:{{ it.subColor }};letter-spacing:-.1px;white-space:nowrap;overflow:hidden;'
    'text-overflow:ellipsis;margin-top:1px">{{ it.sub }}</div>\n'
    '                  <sc-if value="{{ it.isUnmatched }}" hint-placeholder-val="{{ false }}">\n'
    '                    <div style="font-size:11.5px;font-weight:600;color:#C96A00;'
    'margin-top:2px">Not in the stores I compare</div>\n'
    '                  </sc-if>\n'
    '                </div>\n'
    '                <div style="text-align:right;flex:none">\n'
    '                  <div style="display:flex;align-items:center;gap:5px;'
    'justify-content:flex-end">\n'
    '                    <sc-if value="{{ it.isWeighed }}" hint-placeholder-val="{{ false }}">\n'
    '                      <span onclick="{{ it.qtyMinus }}" style="width:22px;height:22px;'
    'border-radius:7px;background:#F4F3EF;display:flex;align-items:center;'
    'justify-content:center;font-size:14px;font-weight:700;color:#4A463F">\u2212</span>\n'
    '                      <span onclick="{{ it.qtyEdit }}" style="font-size:12px;'
    'font-weight:700;color:#4A463F;min-width:44px;text-align:center">{{ it.qtyLabel }}</span>\n'
    '                      <span onclick="{{ it.qtyPlus }}" style="width:22px;height:22px;'
    'border-radius:7px;background:#F4F3EF;display:flex;align-items:center;'
    'justify-content:center;font-size:14px;font-weight:700;color:#4A463F">+</span>\n'
    '                    </sc-if>\n'
    '                    <sc-if value="{{ it.isCounted }}" hint-placeholder-val="{{ true }}">\n'
    '                      <span style="font-size:11.5px;font-weight:600;color:#C2BDB5">'
    '{{ it.qtyLabel }}</span>\n'
    '                    </sc-if>\n'
    '                  </div>\n'
    '                  <div style="font-size:15px;font-weight:700;color:{{ it.priceColor }};'
    'letter-spacing:-.3px;margin-top:1px">{{ it.priceText }}</div>\n'
    '                </div>\n'
    '                <svg width="8" height="14" viewBox="0 0 8 14" style="flex:none">'
    '<path d="M1 1l5 6-5 6" stroke="#CFC9C1" stroke-width="1.8" stroke-linecap="round" '
    'stroke-linejoin="round" fill="none"></path></svg>\n'
    '              </button>\n'
)

NEW_ROW = (
    '              <div style="display:flex;align-items:center;gap:13px;padding:12px 14px;'
    'width:100%;border-top:1px solid rgba(17,17,16,.055)">\n'
    '                <button onclick="{{ it.open }}" style="display:flex;align-items:center;'
    'gap:13px;flex:1;min-width:0;padding:0;text-align:left">\n'
    '                  <div style="width:44px;height:44px;border-radius:12px;'
    'background:{{ it.tint }};display:flex;align-items:center;justify-content:center;'
    'font-size:22px;flex:none">{{ it.emoji }}</div>\n'
    '                  <div style="flex:1;min-width:0">\n'
    '                    <div style="font-size:16px;font-weight:600;color:#111110;'
    'letter-spacing:-.3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">'
    '{{ it.name }}</div>\n'
    '                    <div style="font-size:12.5px;font-weight:{{ it.subWeight }};'
    'color:{{ it.subColor }};letter-spacing:-.1px;white-space:nowrap;overflow:hidden;'
    'text-overflow:ellipsis;margin-top:1px">{{ it.sub }}</div>\n'
    '                    <sc-if value="{{ it.isUnmatched }}" '
    'hint-placeholder-val="{{ false }}">\n'
    '                      <div style="font-size:11.5px;font-weight:600;color:#C96A00;'
    'margin-top:2px">Not in the stores I compare</div>\n'
    '                    </sc-if>\n'
    '                  </div>\n'
    '                </button>\n'
    '                <div style="text-align:right;flex:none">\n'
    '                  <div style="display:flex;align-items:center;gap:4px;'
    'justify-content:flex-end">\n'
    '                    <span onclick="{{ it.qtyMinus }}" style="width:22px;height:22px;'
    'border-radius:7px;background:#F4F3EF;display:flex;align-items:center;'
    'justify-content:center;font-size:14px;font-weight:700;'
    'color:{{ it.minusColor }}">\u2212</span>\n'
    '                    <span onclick="{{ it.qtyEdit }}" style="font-size:12px;'
    'font-weight:700;color:#4A463F;min-width:26px;text-align:center">'
    '{{ it.qtyLabel }}</span>\n'
    '                    <span onclick="{{ it.qtyPlus }}" style="width:22px;height:22px;'
    'border-radius:7px;background:#F4F3EF;display:flex;align-items:center;'
    'justify-content:center;font-size:14px;font-weight:700;color:#4A463F">+</span>\n'
    '                  </div>\n'
    '                  <div style="font-size:15px;font-weight:700;color:{{ it.priceColor }};'
    'letter-spacing:-.3px;margin-top:1px">{{ it.priceText }}</div>\n'
    '                </div>\n'
    '                <button onclick="{{ it.open }}" style="flex:none;padding:0;'
    'display:flex;align-items:center">\n'
    '                  <svg width="8" height="14" viewBox="0 0 8 14" style="flex:none">'
    '<path d="M1 1l5 6-5 6" stroke="#CFC9C1" stroke-width="1.8" stroke-linecap="round" '
    'stroke-linejoin="round" fill="none"></path></svg>\n'
    '                </button>\n'
    '              </div>\n'
)

tpl = swap(tpl, OLD_ROW, NEW_ROW, "ligne d'article")


# --- garde-fous, en deltas ---
def ck(cond, msg):
    if not cond:
        die(msg)


# -- plus aucun onclick imbrique dans la ligne
i0 = tpl.index('<sc-for list="{{ listRows }}"')
i1 = tpl.index("</sc-for>", i0)
row = tpl[i0:i1]
ck(row.count("<button") == 2, "%d boutons dans la ligne (attendu 2)" % row.count("<button"))
ck(row.count("</button>") == 2, "fermetures de bouton desequilibrees dans la ligne")
# le stepper doit se trouver APRES la fermeture du premier bouton
ck(row.index("{{ it.qtyMinus }}") > row.index("</button>"),
   "le stepper est encore a l'interieur du bouton")
ck(row.index("{{ it.qtyPlus }}") > row.index("</button>"),
   "le plus est encore a l'interieur du bouton")
ck(row.index("{{ it.qtyEdit }}") > row.index("</button>"),
   "la saisie de quantite est encore a l'interieur du bouton")
# -- le stepper est unique et sur toutes les lignes
ck(row.count("{{ it.qtyMinus }}") == 1 and row.count("{{ it.qtyPlus }}") == 1
   and row.count("{{ it.qtyEdit }}") == 1, "le stepper n'est pas unique")
ck(row.count("{{ it.qtyLabel }}") == 1, "le libelle de quantite n'est pas unique")
ck(row.count("<sc-if") == 1 and row.count("</sc-if>") == 1,
   "%d <sc-if> dans la ligne (attendu 1 : isUnmatched)" % row.count("<sc-if"))
ck("{{ it.isUnmatched }}" in row, "l'avertissement d'indisponibilite a disparu")
# -- les cles mortes sont parties, la nouvelle est la
ck(tpl.count("isWeighed") == 0, "%d references a isWeighed subsistent" % tpl.count("isWeighed"))
ck(tpl.count("isCounted") == 0, "%d references a isCounted subsistent" % tpl.count("isCounted"))
ck(tpl.count("minusColor") == 2, "%d references a minusColor (attendu 2)"
   % tpl.count("minusColor"))
ck(tpl.count("String(i.qty)") == 1, "le libelle compte n'est pas pose une fois")
ck("('\u00d7' + i.qty)" not in tpl, "l'ancien libelle avec \u00d7 subsiste")
# -- les deux boutons portent padding:0, sinon le navigateur ajoute le sien
ck(row.count("min-width:26px") == 1, "le stepper n'est pas resserre")
ck(row.count("padding:0") == 2, "%d boutons avec padding:0 (attendu 2)"
   % row.count("padding:0"))
# -- le reste de la ligne est intact
for need in ["{{ it.open }}", "{{ it.name }}", "{{ it.sub }}", "{{ it.emoji }}",
             "{{ it.tint }}", "{{ it.priceText }}", "{{ it.priceColor }}",
             "{{ it.subWeight }}", "{{ it.subColor }}"]:
    ck(row.count(need) == 1 or (need == "{{ it.open }}" and row.count(need) == 2),
       "%s apparait %d fois dans la ligne" % (need, row.count(need)))
# -- structure globale : +1 div, +1 bouton, -2 sc-if, -1 span
ck(tpl.count("<div") == orig.count("<div") + 1
   and tpl.count("</div>") == orig.count("</div>") + 1,
   "%d -> %d <div> (attendu +1)" % (orig.count("<div"), tpl.count("<div")))
ck(tpl.count("<button") == orig.count("<button") + 1,
   "%d -> %d boutons (attendu +1)" % (orig.count("<button"), tpl.count("<button")))
ck(tpl.count("<sc-if") == orig.count("<sc-if") - 2
   and tpl.count("</sc-if>") == orig.count("</sc-if>") - 2,
   "%d -> %d <sc-if> (attendu -2)" % (orig.count("<sc-if"), tpl.count("<sc-if")))
ck(tpl.count("<span") == orig.count("<span") - 1,
   "%d -> %d <span> (attendu -1)" % (orig.count("<span"), tpl.count("<span")))
ck(tpl.count("<sc-for") == orig.count("<sc-for"), "le nombre de <sc-for> a change")
ck(tpl.count("<svg") == orig.count("<svg"), "le nombre de <svg> a change")
# -- le travail des correctifs precedents est intact
ck(tpl.count("'kerma_trip'") == 1 and tpl.count("_restoreTrip") == 2,
   "la persistance de la course a bouge")
ck(tpl.count("{{ listRows }}") == 1 and tpl.count("{{ hasListRows }}") == 1,
   "la liste de l'accueil a bouge")
ck(tpl.count("LOWMETA") == 0 and "Recommended restock" not in tpl,
   "la donnee fabriquee de l'accueil est revenue")
ck(tpl.count("{{ !") == 0, "une liaison avec une negation est revenue")

lines[idx] = json.dumps(tpl).replace("/", "\\/") + "</script>\n"
open(path, "w", encoding="utf-8").write("".join(lines))

chk = next(l for l in open(path, encoding="utf-8").read().split("\n")
           if l.strip().startswith('"<!DOCTYPE'))
assert json.JSONDecoder().raw_decode(chk.strip())[0] == tpl, "ECHEC: aller-retour JSON"
n = open(path, encoding="utf-8").read().count("</script>")
assert n == 4, "ECHEC: %d </script> au lieu de 4" % n
print("OK - le stepper est sorti du bouton et passe sur toutes les lignes")
