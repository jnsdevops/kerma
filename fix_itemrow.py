"""KERMA — la ligne d'article : les deux negations disparaissent, et la
pastille qui n'attribuait rien aussi.

TROIS CHOSES, DANS L'ORDRE D'IMPORTANCE.

1. LES DEUX SEULES NEGATIONS DU FICHIER.

Sur 719 liaisons, exactement deux contenaient un `!` :

    {{ !it.isWeighed }}   -> gouverne l'affichage de la quantite sur chaque
                             ligne d'article
    {{ !hasStockData }}   -> gouverne l'etat vide de l'ecran Stock

Partout ailleurs le fichier calcule une cle explicite dans renderVals.
Le moteur x-dc est charge depuis un paquet externe : je ne peux pas lire ce
qu'il fait d'un `!`. Mais le rendu le montre : sur un article au poids, le
stepper ET le libellé gris s'affichaient tous les deux — « − 2 lb + 2 lb ».
Les deux branches sont censees etre exclusives. La negation ne filtrait rien.

Deux cles calculees, `isCounted` et `noStockData`, et la question ne se pose
plus. C'est exactement ce que font les 717 autres liaisons.

2. LA PASTILLE « N ».

    byInitial: 'N', byBg: 'linear-gradient(150deg,#0B7A53,#0E6A49)', byFg: '#fff',

La lettre est ecrite en dur. Tous les articles, de tous les foyers, portent un
« N ». La pastille est censee dire qui a ajoute l'article — mais le partage de
liste n'existe pas encore (mkRow le dit lui-meme : « Tant que le partage de
liste n'existe pas, tout est de l'utilisateur »). Elle n'attribue donc rien.

Et elle coute 22 px, plus 13 px d'ecart, sur une ligne ou le nom de l'article
est tronque : « Chicke… » a 390 px. Trente-cinq pixels rendus au nom,
c'est-a-dire a la seule information que le foyer cherche.

Elle reviendra avec le partage, portant une vraie initiale.

3. UN CONSTRUCTEUR DE LIGNES MORT.

`listItems` construit un jeu de lignes complet — glyph, sub, subColor,
subWeight, qtyLabel, priceText, priceColor, open — a chaque rendu, et
**n'a aucune liaison dans le balisage**. C'est le dixieme mecanisme a moitie
construit de la serie.

Son `qtyLabel: '×'+i.qty` ignorait d'ailleurs les unites au poids : il aurait
affiche « ×2 » pour deux livres de bananes. Il valait mieux qu'il soit mort
que vivant.

`isEmptyListFlag` reste : `{{ isEmptyList }}`, lui, est bien liee.

Et le commentaire « #4/#5/#8 grouped basket : Running low vs Recommended »
decrit un mecanisme supprime au correctif precedent. Il part aussi.

CE QUI N'EST PAS DANS CE CORRECTIF, ET POURQUOI.

Le stepper sur tous les articles. Aujourd'hui seuls les articles au poids ont
`−` / `+` ; « Sourdough bread » affiche « ×1 » sans moyen de changer la
quantite depuis l'accueil.

Le probleme n'est pas la fonction — `setQty` gere les unites comptees
(`step: 1`, plancher a 1). Le probleme est structurel : le stepper est un
`<span onclick>` **a l'interieur** du `<button onclick="{{ it.open }}">` de la
ligne. Il n'y a aucun `stopPropagation` dans tout le fichier. Donc toucher
`+` ouvre peut-etre aussi la fiche de l'article — je ne peux pas le savoir
sans le moteur.

Si c'est le cas, etendre le stepper de 1 ligne a 5 multiplie le defaut par
cinq. Le vrai correctif est de sortir le stepper du bouton, et il se decide
avec une observation : toucher `+` sur un article au poids, et voir si la
fiche s'ouvre.

    python3 fix_itemrow.py index.html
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


# --- 1. isCounted remplace la negation sur la ligne d'article ---
tpl = swap(tpl,
           "        isWeighed: i.unit === 'lb',\n",
           "        isWeighed: i.unit === 'lb',\n"
           "        isCounted: i.unit !== 'lb',\n",
           "cle isCounted dans mkRow")

tpl = swap(tpl,
           '<sc-if value="{{ !it.isWeighed }}" hint-placeholder-val="{{ true }}">',
           '<sc-if value="{{ it.isCounted }}" hint-placeholder-val="{{ true }}">',
           "condition de quantite sur la ligne")

# --- 2. noStockData remplace la negation sur l'ecran Stock ---
tpl = swap(tpl,
           "      stockLow, stockOk, stockMsg, lowPills, pantryTimeline, hasStockData,"
           " stockCategories, hasCategories,\n",
           "      stockLow, stockOk, stockMsg, lowPills, pantryTimeline, hasStockData,"
           " stockCategories, hasCategories,\n"
           "      noStockData: !hasStockData,\n",
           "cle noStockData dans la charge")

tpl = swap(tpl,
           '<sc-if value="{{ !hasStockData }}" hint-placeholder-val="{{ true }}">',
           '<sc-if value="{{ noStockData }}" hint-placeholder-val="{{ true }}">',
           "condition d'etat vide du Stock")

# la charge de repli doit porter la meme cle, sinon l'etat vide casse
# sur le chemin de secours
tpl = swap(tpl,
           "hasRealStock:false, hasStockData:false,",
           "hasRealStock:false, hasStockData:false, noStockData:true,",
           "cle noStockData dans la charge de repli")

# --- 3. la pastille qui n'attribuait rien ---
tpl = swap(tpl,
           "        byInitial: 'N', byBg: 'linear-gradient(150deg,#0B7A53,#0E6A49)',"
           " byFg: '#fff',\n",
           "        // La pastille d'attribution attendra le partage de liste : elle\n"
           "        // portait une lettre ecrite en dur, la meme pour tous les foyers,\n"
           "        // et prenait 35 px au nom de l'article, qui etait tronque.\n",
           "cles de pastille dans mkRow")

tpl = swap(tpl,
           '                <span style="width:22px;height:22px;border-radius:50%;'
           'background:{{ it.byBg }};display:flex;align-items:center;'
           'justify-content:center;font-size:10px;font-weight:700;color:{{ it.byFg }};'
           'flex:none">{{ it.byInitial }}</span>\n',
           "",
           "pastille dans le balisage")

# --- 4. le constructeur de lignes mort ---
DEAD = (
    "    const listItems = items.map(i => {\n"
    "      const o = (i.options && i.chosen>=0) ? i.options[i.chosen] : null;\n"
    "      const unresolved = i.options && i.chosen<0;\n"
    "      return { ...i, glyph: this.gl(i.name),\n"
    "        sub: o ? o.brand : (unresolved ? 'Tap to choose a type' : i.aisle),\n"
    "        subColor: unresolved ? G : '#A6A19A',\n"
    "        subWeight: unresolved ? '600' : '500',\n"
    "        qtyLabel: '\u00d7'+i.qty,\n"
    "        priceText: o ? o.price : (unresolved ? 'Choose' : ''),\n"
    "        priceColor: unresolved ? G : (o && o.best ? G : '#111110'),\n"
    "        open: () => this.openItem(i.id) };\n"
    "    });\n"
)
tpl = swap(tpl, DEAD,
           "    // Un second constructeur de lignes vivait ici, recalcule a chaque\n"
           "    // rendu et lie nulle part dans le balisage. Son libelle de quantite\n"
           "    // ignorait les unites au poids. mkRow est le seul desormais.\n",
           "constructeur de lignes mort")

tpl = swap(tpl,
           "      addMethods, listItems, aisles, isEmptyList: isEmptyListFlag,\n",
           "      addMethods, aisles, isEmptyList: isEmptyListFlag,\n",
           "entree de charge du constructeur mort")

# --- 5. le commentaire qui decrit un mecanisme supprime ---
tpl = swap(tpl,
           "    // \u2500\u2500 #4/#5/#8 grouped basket: Running low (days + confidence)"
           " vs Recommended \u2500\u2500\n",
           "",
           "commentaire perime")


# --- garde-fous, en deltas ---
def ck(cond, msg):
    if not cond:
        die(msg)


# -- plus aucune negation dans une liaison
ck(tpl.count("{{ !") == 0, "%d liaisons avec une negation subsistent" % tpl.count("{{ !"))
ck(tpl.count("{{ it.isCounted }}") == 1, "isCounted n'est pas liee une seule fois")
ck(tpl.count("{{ noStockData }}") == 1, "noStockData n'est pas liee une seule fois")
ck(tpl.count("isCounted: i.unit !== 'lb'") == 1, "isCounted n'est pas calculee une fois")
ck(tpl.count("noStockData: !hasStockData") == 1, "noStockData n'est pas calculee une fois")
ck(tpl.count("noStockData:true") == 1, "la charge de repli ne porte pas noStockData")
ck(tpl.count("noStockData") == 3, "%d occurrences de noStockData (attendu 3)"
   % tpl.count("noStockData"))
# -- les deux branches de quantite restent exclusives et completes
ck(tpl.count('{{ it.isWeighed }}') == 1, "la branche des articles au poids a bouge")
ck(tpl.count("{{ it.qtyLabel }}") == orig.count("{{ it.qtyLabel }}"),
   "le libelle de quantite a bouge")
ck(tpl.count("{{ it.qtyMinus }}") == 1 and tpl.count("{{ it.qtyPlus }}") == 1
   and tpl.count("{{ it.qtyEdit }}") == 1, "le stepper a bouge")
# -- la pastille a disparu, entierement
for s in ["byInitial", "byBg", "byFg"]:
    ck(tpl.count(s) == 0, "%d references a %s subsistent" % (tpl.count(s), s))
# -- le constructeur mort a disparu, et isEmptyList survit
ck(tpl.count("listItems") == 0, "%d references a listItems subsistent"
   % tpl.count("listItems"))
ck(tpl.count("this.gl(") == orig.count("this.gl(") - 1,
   "%d -> %d this.gl( (attendu -1)" % (orig.count("this.gl("), tpl.count("this.gl(")))
ck(tpl.count("isEmptyListFlag") == 2 and tpl.count("{{ isEmptyList }}") == 1,
   "isEmptyList a bouge")
ck("grouped basket" not in tpl, "le commentaire perime subsiste")
# -- le reste de la ligne est intact
for need in ["{{ it.open }}", "{{ it.name }}", "{{ it.sub }}", "{{ it.emoji }}",
             "{{ it.tint }}", "{{ it.isUnmatched }}", "{{ it.priceText }}",
             "{{ it.priceColor }}"]:
    ck(tpl.count(need) == orig.count(need), "%s a bouge" % need)
ck(tpl.count("{{ listRows }}") == 1 and tpl.count("{{ hasListRows }}") == 1,
   "la liste de l'accueil a bouge")
# -- structure : un span de moins (la pastille), rien d'autre
ck(tpl.count("<span") == orig.count("<span") - 1,
   "%d -> %d <span> (attendu -1)" % (orig.count("<span"), tpl.count("<span")))
ck(tpl.count("<div") == orig.count("<div") and tpl.count("</div>") == orig.count("</div>"),
   "le nombre de <div> a change")
ck(tpl.count("<sc-if") == orig.count("<sc-if")
   and tpl.count("</sc-if>") == orig.count("</sc-if>"), "le nombre de <sc-if> a change")
ck(tpl.count("<sc-for") == orig.count("<sc-for"), "le nombre de <sc-for> a change")
ck(tpl.count("<button") == orig.count("<button"), "le nombre de boutons a change")
# -- le travail des deux correctifs precedents est intact
ck(tpl.count("'kerma_trip'") == 1 and tpl.count("_restoreTrip") == 2,
   "la persistance de la course a bouge")
ck(tpl.count("LOWMETA") == 0 and "Recommended restock" not in tpl,
   "la donnee fabriquee de l'accueil est revenue")
# « Recommended trip » reste : la ou l'optimiseur recommande vraiment
ck(tpl.count("Recommended") == 1, "%d occurrences de Recommended (attendu 1)"
   % tpl.count("Recommended"))

lines[idx] = json.dumps(tpl).replace("/", "\\/") + "</script>\n"
open(path, "w", encoding="utf-8").write("".join(lines))

chk = next(l for l in open(path, encoding="utf-8").read().split("\n")
           if l.strip().startswith('"<!DOCTYPE'))
assert json.JSONDecoder().raw_decode(chk.strip())[0] == tpl, "ECHEC: aller-retour JSON"
n = open(path, encoding="utf-8").read().count("</script>")
assert n == 4, "ECHEC: %d </script> au lieu de 4" % n
print("OK - aucune negation dans une liaison, pastille retiree, constructeur mort supprime")
