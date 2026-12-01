"""KERMA — l'ecran Savings cesse d'entourer son seul chiffre honnete de trois
aveux d'absence.

CE QUE J'AVAIS DIT, ET QUI ETAIT FAUX.

J'ai ecrit dans l'audit que Savings etait « une pile de vides avant la
premiere course ». C'est l'inverse. Avant la premiere course, `hasTrips`
(tripN>=1) masque tout : l'ecran n'affiche qu'une carte, « No trips yet »,
avec un texte honnete. Rien a corriger la.

LE VRAI DEFAUT : IL SE DECLENCHE A LA FIN DE LA PREMIERE COURSE.

Des que tripN passe a 1, le bloc s'ouvre et cinq sections apparaissent.
Trois d'entre elles sont alimentees par des constantes, pas par des donnees.
Rien dans le fichier ne les calcule. Elles afficheront ces memes valeurs
apres une course, apres dix, apres cent.

Donc au moment precis ou le foyer termine sa premiere course et vient voir
ce que Kerma lui a fait gagner, il trouve :

    $7.40                         <- vrai, mesure, la raison d'etre du produit
    Weekly budget    — spent / — remaining
                     « Weekly spend tracking isn't built yet »
    Household Health Score        « Not scored yet », anneau a zero
    Price tracker · OC            un titre et une carte blanche vide
    Trip history     Ralphs — Irvine · $7.40   <- vrai

Le seul chiffre honnete de l'ecran est encadre par trois sections qui
annoncent qu'elles ne savent rien. Et l'une d'elles le dit en toutes
lettres : un produit ne previent pas son utilisateur qu'une fonction n'est
pas construite, il ne montre pas la section.

CE QUE FAIT CE CORRECTIF.

  1. Le budget hebdomadaire et le score du foyer sont supprimes — balisage
     et constantes. Ils ne mesurent rien et ne peuvent rien mesurer. Le
     balisage reste dans git au commit 4917f78 : le jour ou le backend
     calcule un score, il se recolle.
  2. Le suivi de prix est masque tant que sa liste est vide. Lui a une
     source qui arrive — price_history se remplit a la premiere course —
     donc sa section est conservee, simplement conditionnee.
  3. Restent la carte sombre (vrai), le graphique a trois courses (deja
     conditionne) et l'historique (vrai).

ATTENTION, POUR PLUS TARD : `priceTracker` et `hasPriceTracker` doivent
changer ensemble. Le jour ou la liste est alimentee, le drapeau doit suivre.

    python3 fix_savings.py index.html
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


def one(txt, s, label):
    if txt.count(s) != 1:
        die("%s trouve %d fois" % (label, txt.count(s)))
    return txt.index(s)


def swap(txt, old, new, label):
    if txt.count(old) != 1:
        die("%s trouve %d fois" % (label, txt.count(old)))
    return txt.replace(old, new, 1)


# --- 1. budget hebdomadaire + score du foyer : decoupe par bornes ---
A = "          <!-- WEEKLY BUDGET -->"
B = "          <!-- PRICE TRACKER -->"
a = one(tpl, A, "borne du budget hebdomadaire")
b = one(tpl, B, "borne du suivi de prix")
if not a < b:
    die("les deux sections ne sont pas dans l'ordre attendu")
cut = tpl[a:b]
if len(cut) != 3999:
    die("la coupe fait %d caracteres au lieu de 3999" % len(cut))
# la coupe doit contenir exactement les deux sections visees, et rien d'autre
for must in ["Weekly budget", "Household Health Score", "{{ weeklySpent }}",
             "{{ weeklyNote }}", "{{ scoreNum }}", "{{ scoreMetrics }}"]:
    if must not in cut:
        die("la coupe ne contient pas %s" % must)
for must_not in ["Price tracker", "Trip history", "{{ trips }}", "{{ bars }}",
                 "{{ priceTracker }}", "savedTotalBig"]:
    if must_not in cut:
        die("la coupe deborde sur %s" % must_not)
if cut.count("<div") != cut.count("</div>"):
    die("la coupe est desequilibree : %d <div> ouverts, %d fermes"
        % (cut.count("<div"), cut.count("</div>")))
if cut.count("<sc-if") or cut.count("</sc-if>"):
    die("la coupe contient une condition, ce n'etait pas prevu")
tpl = tpl[:a] + tpl[b:]

# --- 2. le suivi de prix attend d'avoir des donnees ---
tpl = swap(tpl,
           "          <!-- PRICE TRACKER -->\n",
           "          <!-- PRICE TRACKER : masque tant que la liste est vide. La\n"
           "               source arrive avec price_history, a la premiere course. -->\n"
           '          <sc-if value="{{ hasPriceTracker }}" '
           'hint-placeholder-val="{{ false }}">\n',
           "ouverture du suivi de prix")

tpl = swap(tpl,
           "            </sc-for>\n"
           "          </div>\n"
           "\n"
           '          <div style="font-size:15px;font-weight:700;color:#111110;'
           'letter-spacing:-.3px;margin:26px 4px 11px">Trip history</div>\n',
           "            </sc-for>\n"
           "          </div>\n"
           "          </sc-if>\n"
           "\n"
           '          <div style="font-size:15px;font-weight:700;color:#111110;'
           'letter-spacing:-.3px;margin:26px 4px 11px">Trip history</div>\n',
           "fermeture du suivi de prix")

# --- 3. la charge : les constantes partent, un drapeau arrive ---
# Le gabarit stocke les echappements JS en clair : les six caracteres
# barre-oblique-u-2-0-1-4, pas le tiret cadratin. On construit donc
# l'ancre caractere par caractere, pour qu'aucune transcription ne
# puisse la reinterpreter.
U = "\\u"
EM = U + "2014"
AP = U + "2019"
OLD_PAYLOAD = (
    "      weeklySpent:'" + EM + "', weeklyRemaining:'" + EM
    + "', weeklyBudgetW:'0%',\n"
    "      weeklyNote:'Weekly spend tracking isn" + AP + "t built yet " + EM
    + " based only on completed trips.',\n"
    "      scoreNum:'" + EM + "', scoreOf:'', scoreLabel:'Not scored yet',\n"
    "      scoreRingDash:'0 100',\n"
    "      scoreMetrics:[],\n"
    "      priceTracker:[],\n"
)
tpl = swap(tpl, OLD_PAYLOAD,
           "      // Le budget hebdomadaire et le score du foyer etaient deux sections\n"
           "      // entieres alimentees par des constantes : un tiret, un zero, une\n"
           "      // liste vide, et l'aveu qu'une fonction n'etait pas construite. Elles\n"
           "      // apparaissaient a la fin de la premiere course, autour du seul\n"
           "      // chiffre honnete de l'ecran. Le balisage est dans git a 4917f78.\n"
           "      // Les deux cles ci-dessous changent ensemble : le jour ou la liste\n"
           "      // est alimentee, le drapeau doit suivre.\n"
           "      priceTracker:[], hasPriceTracker:false,\n",
           "constantes de la charge Savings")


# --- garde-fous, en deltas ---
def ck(cond, msg):
    if not cond:
        die(msg)


# -- les deux sections mortes ont disparu, en entier
for s in ["weeklySpent", "weeklyRemaining", "weeklyBudgetW", "weeklyNote",
          "scoreNum", "scoreOf", "scoreLabel", "scoreRingDash", "scoreMetrics",
          "Weekly budget", "Household Health Score"]:
    ck(tpl.count(s) == 0, "%d references a %s subsistent" % (tpl.count(s), s))
ck("built yet" not in tpl, "l'aveu sur la fonction non construite subsiste")
ck("Not scored yet" not in tpl, "« Not scored yet » subsiste")
# -- le suivi de prix est conditionne, une seule fois
ck(tpl.count("{{ hasPriceTracker }}") == 1, "la condition du suivi de prix n'est pas unique")
ck(tpl.count("hasPriceTracker:false") == 1, "le drapeau n'est pas pose une fois")
ck(tpl.count("{{ priceTracker }}") == 1, "le suivi de prix a bouge")
ck(tpl.count("Price tracker") == 1, "l'intitule du suivi de prix a bouge")
# -- ce qui est vrai sur cet ecran est intact
for need in ["{{ savedTotalBig }}", "{{ savedDashTitle }}", "{{ savedDashSub }}",
             "{{ verifiedNote }}", "{{ trips }}", "{{ bars }}", "{{ hasTrips }}",
             "{{ isFirstTime }}", "{{ showChart }}", "{{ showProjection }}",
             "No trips yet", "Trip history"]:
    ck(tpl.count(need) == orig.count(need), "%s a bouge" % need)
# -- structure : une condition de plus, et les div des deux sections en moins
ck(tpl.count("<sc-if") == orig.count("<sc-if") + 1
   and tpl.count("</sc-if>") == orig.count("</sc-if>") + 1,
   "%d -> %d <sc-if> (attendu +1)" % (orig.count("<sc-if"), tpl.count("<sc-if")))
ck(tpl.count("<div") == orig.count("<div") - 15
   and tpl.count("</div>") == orig.count("</div>") - 15,
   "%d -> %d <div> (attendu -15)" % (orig.count("<div"), tpl.count("<div")))
ck(tpl.count("<sc-for") == orig.count("<sc-for") - 1,
   "%d -> %d <sc-for> (attendu -1 : scoreMetrics)"
   % (orig.count("<sc-for"), tpl.count("<sc-for")))
ck(tpl.count("<button") == orig.count("<button"), "le nombre de boutons a change")
# -- le travail des correctifs precedents est intact
ck(tpl.count("'kerma_trip'") == 1 and tpl.count("_restoreTrip") == 2,
   "la persistance de la course a bouge")
ck(tpl.count("{{ listRows }}") == 1 and tpl.count("{{ it.qtyPlus }}") == 1,
   "l'accueil ou le stepper ont bouge")
ck(tpl.count("{{ !") == 0, "une liaison avec une negation est revenue")

lines[idx] = json.dumps(tpl).replace("/", "\\/") + "</script>\n"
open(path, "w", encoding="utf-8").write("".join(lines))

chk = next(l for l in open(path, encoding="utf-8").read().split("\n")
           if l.strip().startswith('"<!DOCTYPE'))
assert json.JSONDecoder().raw_decode(chk.strip())[0] == tpl, "ECHEC: aller-retour JSON"
n = open(path, encoding="utf-8").read().count("</script>")
assert n == 4, "ECHEC: %d </script> au lieu de 4" % n
print("OK - Savings n'affiche plus que ce qu'il mesure")
