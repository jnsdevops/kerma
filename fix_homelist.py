"""KERMA — l'accueil affiche enfin tous les articles de la liste.

LE BUG. L'accueil n'a qu'une seule liste rendue :

    <sc-for list="{{ recommended }}" as="it">

Et `recommended` est construit en EXCLUANT tout ce qu'une table ecrite a la
main reconnait :

    const LOWMETA = {
      milk:{days:'2 days left',conf:97}, coffee:{days:'3 days left',conf:84},
      egg:{days:'3 days left',conf:92}, 'paper towel':{days:'5 days left',conf:88}
    };
    const lowKeyOf = (nm)=>{ ... };
    const runningLow = [], recommended = [];
    items.forEach(i=>{ lowKeyOf(i.name) ? runningLow.push(...) : recommended.push(...) });

Les articles reconnus partent dans `runningLow` — qui n'a **aucune liaison
dans le balisage**. Resultat : ajouter « Milk », « Eggs », « Coffee » ou
« Paper towels » a sa liste, et ne pas les voir sur l'ecran d'accueil. Ils
sont bien dans la liste, comptes dans « 5 items », presents dans le plan et
sur l'ecran de courses. Simplement invisibles la ou le foyer regarde
d'abord. Ce sont les quatre produits les plus courants d'un panier.

Mesure sur une liste de cinq articles dont Milk, Eggs et Coffee :
l'accueil en affichait DEUX.

DEUX AUTRES CHOSES QUE CE BLOC FAISAIT MAL.

`LOWMETA` est de la donnee fabriquee : « 2 days left », « 97% sure » pour un
foyer dont Kerma n'a jamais rien observe. Elle n'etait heureusement pas
affichee — mais elle n'a rien a faire dans le fichier servi. La vraie
prevision vient du serveur et s'affiche sur l'ecran Stock, derriere un etat
vide honnete.

Et le titre, « Recommended restock », promet une recommandation alors que la
section n'affiche que ce que le foyer vient d'ecrire. Le mot perd son sens
avant d'en avoir eu un. Il le reprendra quand des courses auront nourri le
modele.

CE QUE FAIT CE CORRECTIF.

  1. `LOWMETA`, `lowKeyOf` et la scission disparaissent. Une seule liste :
     tous les articles, dans l'ordre de la liste.
  2. Le titre devient « Your list », sans l'etoile — une liste n'est pas une
     suggestion.
  3. La section ne s'affiche plus du tout quand la liste est vide, au lieu
     d'annoncer « Recommended restock (0) ».

    python3 fix_homelist.py index.html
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


# --- 1. la table fabriquee et la scission s'en vont ---
OLD_HEAD = (
    "const LOWMETA = {\n"
    "      milk:{days:'2 days left',conf:97}, coffee:{days:'3 days left',conf:84},\n"
    "      egg:{days:'3 days left',conf:92}, 'paper towel':{days:'5 days left',conf:88}\n"
    "    };\n"
    "    const lowKeyOf = (nm)=>{ const l=nm.toLowerCase(); return Object.keys(LOWMETA)"
    ".find(k=>l.includes(k)||k.includes(l.split(' ')[0])); };\n"
)
tpl = swap(tpl, OLD_HEAD,
           "// Une table de predictions ecrite a la main decidait quels articles\n"
           "    // l'accueil affichait. Les quatre qu'elle reconnaissait partaient\n"
           "    // dans une liste que le balisage ne lie nulle part : ajouter du lait\n"
           "    // a sa liste, et ne pas le voir. La vraie prevision vit ailleurs :\n"
           "    // elle vient du serveur et s'affiche sur l'ecran Stock, derriere\n"
           "    // un etat vide honnete.\n",
           "table LOWMETA")

OLD_SPLIT = (
    "    const runningLow = [], recommended = [];\n"
    "    items.forEach(i=>{\n"
    "      const k = lowKeyOf(i.name);\n"
    "      if (k){\n"
    "        const m = LOWMETA[k];\n"
    "        const confColor = m.conf>=90 ? '#0B7A53' : (m.conf>=70 ? '#C9912B' : '#C0392B');\n"
    "        runningLow.push({ ...mkRow(i), days:m.days, conf:m.conf+'% sure', confColor });\n"
    "      } else recommended.push(mkRow(i));\n"
    "    });\n"
    "    const runningLowCount = runningLow.length, recommendedCount = recommended.length;\n"
)
tpl = swap(tpl, OLD_SPLIT,
           "    // Une seule liste, et elle contient tout ce que le foyer a ecrit.\n"
           "    const listRows = items.map(mkRow);\n"
           "    const listRowsCount = listRows.length;\n",
           "scission runningLow / recommended")

# --- 2. la charge expose la liste entiere ---
tpl = swap(tpl,
           "      runningLow, recommended, runningLowCount, recommendedCount,\n",
           "      listRows, listRowsCount, hasListRows: listRowsCount > 0,\n",
           "cles de liste dans la charge")

# --- 3. le balisage : titre honnete, section masquee si vide ---
OLD_MK = (
    '<!-- RECOMMENDED RESTOCK -->\n'
    '          <div style="display:flex;align-items:center;gap:7px;margin:22px 4px 10px">\n'
    '            <span style="color:#0B7A53;font-size:12px">\u2726</span>\n'
    '            <span style="font-size:13px;font-weight:700;color:#111110;'
    'letter-spacing:-.2px">Recommended restock</span>\n'
    '            <span style="font-size:13px;font-weight:600;color:#A6A19A">'
    '({{ recommendedCount }})</span>\n'
    '          </div>\n'
    '          <div style="background:#fff;border-radius:20px;overflow:hidden;'
    'box-shadow:0 1px 3px rgba(17,17,16,.05)">\n'
    '            <sc-for list="{{ recommended }}" as="it"'
)
NEW_MK = (
    '<!-- LISTE DU FOYER -->\n'
    '          <sc-if value="{{ hasListRows }}" hint-placeholder-val="{{ true }}">\n'
    '          <div style="display:flex;align-items:center;gap:7px;margin:22px 4px 10px">\n'
    '            <span style="font-size:13px;font-weight:700;color:#111110;'
    'letter-spacing:-.2px">Your list</span>\n'
    '            <span style="font-size:13px;font-weight:600;color:#A6A19A">'
    '({{ listRowsCount }})</span>\n'
    '          </div>\n'
    '          <div style="background:#fff;border-radius:20px;overflow:hidden;'
    'box-shadow:0 1px 3px rgba(17,17,16,.05)">\n'
    '            <sc-for list="{{ listRows }}" as="it"'
)
tpl = swap(tpl, OLD_MK, NEW_MK, "en-tete de la section de liste")

tpl = swap(tpl,
           "</sc-for>\n"
           "          </div>\n"
           "\n"
           "\n"
           "          </div>\n"
           "        </sc-if>\n"
           '        <sc-if value="{{ isShop }}"',
           "</sc-for>\n"
           "          </div>\n"
           "          </sc-if>\n"
           "\n"
           "\n"
           "          </div>\n"
           "        </sc-if>\n"
           '        <sc-if value="{{ isShop }}"',
           "fermeture de la section de liste")


# --- garde-fous, en deltas ---
def ck(cond, msg):
    if not cond:
        die(msg)


ck(tpl.count("LOWMETA") == 0, "%d references a LOWMETA subsistent" % tpl.count("LOWMETA"))
ck(tpl.count("lowKeyOf") == 0, "%d references a lowKeyOf subsistent" % tpl.count("lowKeyOf"))
ck("days left',conf:" not in tpl, "des predictions ecrites a la main subsistent")
ck(tpl.count("% sure'") == 0, "un pourcentage de confiance fabrique subsiste")
ck(tpl.count("runningLow") == 0,
   "%d references a runningLow subsistent" % tpl.count("runningLow"))
ck(tpl.count("recommended") == 0,
   "%d references a recommended subsistent" % tpl.count("recommended"))
ck("const listRows = items.map(mkRow);" in tpl, "la liste unique n'est pas construite")
ck(tpl.count("{{ listRows }}") == 1, "la liste n'est pas liee une seule fois")
ck(tpl.count("{{ listRowsCount }}") == 1, "le compte n'est pas lie une seule fois")
ck(tpl.count("{{ hasListRows }}") == 1, "la condition d'affichage n'est pas liee une fois")
ck(tpl.count("hasListRows: listRowsCount > 0") == 1,
   "la condition d'affichage n'est pas calculee une fois")
ck(tpl.count("Your list<") == 1, "le titre n'est pas pose une fois")
ck("Recommended restock" not in tpl, "l'ancien titre subsiste")
ck(tpl.count("const mkRow = (i)=>{") == 1, "mkRow a bouge")
for need in ["{{ it.qtyMinus }}", "{{ it.qtyPlus }}", "{{ it.open }}", "{{ it.name }}",
             "{{ it.qtyLabel }}", "{{ it.sub }}"]:
    ck(tpl.count(need) == orig.count(need), "%s a bouge" % need)
for need in ["{{ stockLow }}", "{{ hasStockData }}", "No purchase history yet"]:
    ck(tpl.count(need) == orig.count(need), "%s a bouge" % need)
ck(tpl.count("<sc-if") == orig.count("<sc-if") + 1
   and tpl.count("</sc-if>") == orig.count("</sc-if>") + 1,
   "%d -> %d <sc-if> (attendu +1)" % (orig.count("<sc-if"), tpl.count("<sc-if")))
ck(tpl.count("<sc-for") == orig.count("<sc-for"), "le nombre de <sc-for> a change")
ck(tpl.count("<span") == orig.count("<span") - 1,
   "%d -> %d <span> (attendu -1 : l'etoile)" % (orig.count("<span"), tpl.count("<span")))
ck(tpl.count("<div") == orig.count("<div") and tpl.count("</div>") == orig.count("</div>"),
   "le nombre de <div> a change")
ck(tpl.count("<button") == orig.count("<button"), "le nombre de boutons a change")
ck(tpl.count("'kerma_trip'") == 1 and tpl.count("_restoreTrip") == 2,
   "la persistance de la course a bouge")

lines[idx] = json.dumps(tpl).replace("/", "\\/") + "</script>\n"
open(path, "w", encoding="utf-8").write("".join(lines))

chk = next(l for l in open(path, encoding="utf-8").read().split("\n")
           if l.strip().startswith('"<!DOCTYPE'))
assert json.JSONDecoder().raw_decode(chk.strip())[0] == tpl, "ECHEC: aller-retour JSON"
n = open(path, encoding="utf-8").read().count("</script>")
assert n == 4, "ECHEC: %d </script> au lieu de 4" % n
print("OK - l'accueil affiche tous les articles, et la table fabriquee a disparu")
