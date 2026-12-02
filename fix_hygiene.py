"""KERMA — hygiene : le salut, l'action destructrice, et deux blocs morts.

QUATRE CHOSES, SANS RAPPORT ENTRE ELLES SINON QU'AUCUNE N'AURAIT DU RESTER.

1. « Good morning, T ».

Le nom affiche vient de la partie locale de l'adresse e-mail :

    const local = email.split('@')[0] || 'there';
    return local.split(/[._-]/).map(w => w.charAt(0).toUpperCase()+w.slice(1))
                .join(' ');

Pour une adresse comme `t@…`, cela donne « T ». Le foyer est donc salue par
une lettre. Dans un produit dont la promesse est de connaitre le foyer,
c'est la premiere chose que l'ecran dit, et elle dit l'inverse.

Le nom n'est retenu que s'il ressemble a un nom — trois lettres au moins.
Sinon on ne salue personne : « Good morning » tout court. Mieux vaut ne pas
nommer que mal nommer. La pastille d'avatar garde son initiale : une
initiale dans un rond est une convention, pas une adresse.

2. « Reset history » au milieu de l'accueil.

Le bouton efface l'historique d'achats et les courses passees. Il a bien une
confirmation — `window.confirm`, explicite sur ce qui part et ce qui reste —
mais il flotte seul, aligne a droite, entre la carte d'Astride et la liste.
Une action de compte vit avec les autres actions de compte : il rejoint
l'ecran Profil, juste au-dessus de « Log out ».

3. Le bloc `verifyLines`, mort depuis longtemps.

Un `<sc-if value="{{ false }}">` de 2 104 caracteres, avec quatre lignes de
ticket ecrites en dur — « Whole milk · Clover $5.49 », « Coffee · Peet's
$8.54 »… Son propre commentaire dit qu'il ne doit jamais etre montre. La
vraie section existe et fonctionne : `recLines`, branchee sur la reponse de
`/v1/receipt/reconcile`.

ATTENTION : ce bloc mort contient aussi une phrase qui, elle, est bonne —
« This number is auditable — measured against what you actually paid. »
Elle n'est affichee nulle part aujourd'hui. Elle part avec le bloc. Si tu la
veux, sa place est dans la section vivante, et c'est un autre correctif.

4. `doneConfirm`, onzieme mecanisme a moitie construit.

Il est dans la charge, lie a aucun bouton, et fait doublon avec
`skipVerify`, qui est liee. La vraie chaine passe par `finishTrip` →
`verifyReceipt` / `skipVerify` → `finishVerified` → `recordTrip`. Et
`_legacyDoneConfirm` est mort tout court : ni liaison, ni entree de charge,
ni appelant. Il ecrivait encore « Walmart » en dur comme magasin par defaut.

    python3 fix_hygiene.py index.html
Rien n'est ecrit si une seule ancre manque.
"""
import json
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "index.html"
lines = open(path, encoding="utf-8").readlines()
idx = next(i for i, l in enumerate(lines) if l.strip().startswith('"<!DOCTYPE'))
tpl, _ = json.JSONDecoder().raw_decode(lines[idx].strip())
orig = tpl

# ce que les coupes emportent : calcule, jamais devine
gone = {"<div": 0, "</div>": 0, "<button": 0, "</button>": 0,
        "<sc-if": 0, "</sc-if>": 0, "<sc-for": 0, "<span": 0}


def die(msg):
    sys.exit("ERREUR: " + msg + " - RIEN MODIFIE")


def tally(cut):
    for k in gone:
        gone[k] += cut.count(k)


def swap(txt, old, new, label):
    if txt.count(old) != 1:
        die("%s trouve %d fois" % (label, txt.count(old)))
    return txt.replace(old, new, 1)


def cut_out(txt, start_s, end_s, label, must, must_not):
    if txt.count(start_s) != 1:
        die("debut de %s trouve %d fois" % (label, txt.count(start_s)))
    a = txt.index(start_s)
    b = txt.index(end_s, a) + len(end_s)
    piece = txt[a:b]
    for s in must:
        if s not in piece:
            die("la coupe %s ne contient pas %s" % (label, s))
    for s in must_not:
        if s in piece:
            die("la coupe %s deborde sur %s" % (label, s))
    if piece.count("<div") != piece.count("</div>"):
        die("la coupe %s est desequilibree en <div>" % label)
    if piece.count("<sc-if") != piece.count("</sc-if>"):
        die("la coupe %s est desequilibree en <sc-if>" % label)
    tally(piece)
    return txt[:a] + txt[b:]


# --- 1. le salut ---
tpl = swap(tpl,
           "  _tripOwner(){\n",
           "  // Le nom affiche vient de l'adresse e-mail, faute de mieux. Il n'est\n"
           "  // retenu que s'il ressemble a un nom : trois lettres au moins. Sinon\n"
           "  // on ne salue personne, plutot que de saluer une initiale.\n"
           "  _displayName(){\n"
           "    const sess = this.state.session;\n"
           "    const email = (sess && sess.email) || '';\n"
           "    const local = email.split('@')[0] || '';\n"
           "    const nm = local.split(/[._-]/)\n"
           "      .map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ').trim();\n"
           "    return /[A-Za-z]{3}/.test(nm) ? nm : '';\n"
           "  }\n"
           "  _tripOwner(){\n",
           "methode de nom affiche")

tpl = swap(tpl,
           "      userDisplayName: (() => {\n"
           "        const email = (s.session && s.session.email) || '';\n"
           "        const local = email.split('@')[0] || 'there';\n"
           "        return local.split(/[._-]/).map(w => w.charAt(0).toUpperCase()"
           "+w.slice(1)).join(' ');\n"
           "      })(),\n",
           "      userDisplayName: this._displayName(),\n"
           "      greetingLine: this._displayName()\n"
           "        ? (GREETING_WORD + ', ' + this._displayName()) : GREETING_WORD,\n",
           "calcul du nom affiche")

tpl = swap(tpl,
           ">{{ greetingWord }}, {{ userDisplayName }}</div>",
           ">{{ greetingLine }}</div>",
           "liaison du salut")

# --- 2. « Reset history » rejoint les actions de compte ---
RESET_HOME = (
    '          <div style="display:flex;justify-content:flex-end;margin:16px 4px 0">\n'
    '            <button onclick="{{ clearStock }}" style="background:none;'
    'border:1px solid rgba(17,17,16,.12);border-radius:20px;padding:6px 13px;'
    'font-size:12px;font-weight:600;color:#8A857D">{{ clearStockLabel }}</button>\n'
    '          </div>\n'
    '\n'
)
if tpl.count(RESET_HOME) != 1:
    die("le bouton de reinitialisation sur l'accueil est introuvable")
tally(RESET_HOME)
tpl = tpl.replace(RESET_HOME, "", 1)

tpl = swap(tpl,
           "          <!-- LOGOUT -->\n",
           "          <!-- REINITIALISATION : une action destructrice vit avec les\n"
           "               autres actions de compte, pas au milieu de l'accueil. -->\n"
           '          <button onclick="{{ clearStock }}" style="width:100%;'
           'text-align:center;background:#fff;border:1px solid rgba(17,17,16,.12);'
           'border-radius:14px;padding:13px;font-size:14px;font-weight:700;'
           'color:#8A857D;margin-bottom:9px">{{ clearStockLabel }}</button>\n'
           "\n"
           "          <!-- LOGOUT -->\n",
           "emplacement de la reinitialisation sur le profil")

# --- 3. le bloc verifyLines, mort ---
tpl = cut_out(
    tpl,
    "          <!-- line items \u2014 hidden until real receipt scanning exists; verifyLines",
    "          </sc-if>\n\n",
    "verifyLines (balisage)",
    must=["{{ verifyLines }}", '<sc-if value="{{ false }}"', "{{ l.k }}"],
    must_not=["{{ recLines }}", "{{ recPaid }}", "{{ finishVerified }}",
              "{{ recSameStore }}"])

VL_PAYLOAD_START = "      // Bloc multi-magasins retire : Walmart 48,30 $, Target 35,45 $, un\n"
VL_PAYLOAD_END = "      ],\n"
if tpl.count(VL_PAYLOAD_START) != 1:
    die("la charge verifyLines est introuvable")
a = tpl.index(VL_PAYLOAD_START)
b = tpl.index(VL_PAYLOAD_END, a) + len(VL_PAYLOAD_END)
piece = tpl[a:b]
if "verifyLines:[" not in piece or "Whole milk" not in piece:
    die("la coupe de la charge verifyLines ne contient pas ce qu'elle devrait")
if len(piece) > 700:
    die("la coupe de la charge verifyLines fait %d caracteres, c'est trop" % len(piece))
tpl = tpl[:a] + tpl[b:]

# --- 4. doneConfirm et son ancetre ---
tpl = swap(tpl, " doneConfirm:this.doneConfirm,", "", "entree de charge doneConfirm")
# la methode elle-meme fait doublon avec skipVerify, qui est liee
tpl = swap(tpl, "  doneConfirm = () => this.recordTrip(false);\n", "",
           "definition de doneConfirm")

LEGACY = (
    "  _legacyDoneConfirm = () => {\n"
    "    this.setState(s => ({\n"
    "      doneTrips: [...s.doneTrips, { store: this._tripStore || \"Walmart\","
    " date:'Today', items: Object.keys(s.checked).length+' items',"
    " amt: s.pendingSaved }],\n"
    "      flow:null, screen:'savings', checked:{}\n"
    "    }));\n"
    "    this._clearTrip();\n"
    "    this.toTop();\n"
    "  };\n"
)
if tpl.count(LEGACY) != 1:
    die("_legacyDoneConfirm introuvable (%d)" % tpl.count(LEGACY))
tpl = tpl.replace(LEGACY, "", 1)


# --- garde-fous ---
def ck(cond, msg):
    if not cond:
        die(msg)


# -- 1. le salut
ck(tpl.count("_displayName(){") == 1, "la methode de nom n'est pas definie une fois")
ck(tpl.count("this._displayName()") == 3,
   "%d appels a _displayName (attendu 3)" % tpl.count("this._displayName()"))
ck(tpl.count("{{ greetingLine }}") == 1, "le salut n'est pas lie une seule fois")
ck(tpl.count("{{ greetingWord }}") == 0, "l'ancien salut en deux morceaux subsiste")
ck(tpl.count("{{ userDisplayName }}") == 1,
   "%d liaisons du nom (attendu 1 : le profil)" % tpl.count("{{ userDisplayName }}"))
ck(tpl.count("{{ userInitial }}") == 2, "la pastille d'avatar a bouge")
ck("|| 'there'" not in tpl, "l'ancien nom de repli subsiste")
# -- 2. la reinitialisation a traverse, une seule fois
ck(tpl.count("{{ clearStock }}") == 1, "le bouton de reinitialisation n'est pas unique")
ck(tpl.count("{{ clearStockLabel }}") == 1, "le libelle de reinitialisation n'est pas unique")
ck(tpl.index("{{ clearStock }}") > tpl.index("<!-- LISTE DU FOYER -->"),
   "la reinitialisation est encore avant la liste de l'accueil")
ck(tpl.index("{{ clearStock }}") < tpl.index("{{ logout }}"),
   "la reinitialisation n'est pas au-dessus de la deconnexion")
# -- 3. et 4. les blocs morts ont disparu, en entier
for s in ["verifyLines", "Whole milk", "Lucerne", "_legacyDoneConfirm", "doneConfirm"]:
    ck(tpl.count(s) == 0, "%d references a %s subsistent" % (tpl.count(s), s))
ck(tpl.count('<sc-if value="{{ false }}"') == orig.count('<sc-if value="{{ false }}"') - 1,
   "le nombre de conditions toujours fausses n'a pas baisse de 1")
# -- ce qui est vivant sur l'ecran de reconciliation est intact
for need in ["{{ recLines }}", "{{ recPaid }}", "{{ recExpected }}", "{{ recGap }}",
             "{{ recSameStore }}", "{{ finishVerified }}", "{{ hasRecLines }}",
             "{{ logout }}", "{{ userEmailSub }}"]:
    ck(tpl.count(need) == orig.count(need), "%s a bouge" % need)
# -- la chaine de fin de course est intacte
for need in ["{{ finishTrip }}", "{{ verifyReceipt }}", "{{ skipVerify }}",
             "_recordTripServer", "_expectedFromPlan"]:
    ck(tpl.count(need) == orig.count(need), "%s a bouge" % need)
# un seul appel a recordTrip disparait : celui du doublon doneConfirm
ck(tpl.count("recordTrip") == orig.count("recordTrip") - 1,
   "%d -> %d recordTrip (attendu -1)"
   % (orig.count("recordTrip"), tpl.count("recordTrip")))
ck(tpl.count("this.recordTrip(false)") == 1 and tpl.count("this.recordTrip(true)") == 1,
   "les deux issues de fin de course ne sont plus uniques")
# -- structure : exactement ce que les coupes ont emporte, plus le bouton deplace
ck(tpl.count("<div") == orig.count("<div") - gone["<div"],
   "%d -> %d <div> (attendu -%d)"
   % (orig.count("<div"), tpl.count("<div"), gone["<div"]))
ck(tpl.count("</div>") == orig.count("</div>") - gone["</div>"],
   "fermetures de <div> desequilibrees")
ck(tpl.count("<sc-if") == orig.count("<sc-if") - gone["<sc-if"],
   "%d -> %d <sc-if> (attendu -%d)"
   % (orig.count("<sc-if"), tpl.count("<sc-if"), gone["<sc-if"]))
ck(tpl.count("</sc-if>") == orig.count("</sc-if>") - gone["</sc-if>"],
   "fermetures de <sc-if> desequilibrees")
ck(tpl.count("<sc-for") == orig.count("<sc-for") - gone["<sc-for"],
   "%d -> %d <sc-for> (attendu -%d)"
   % (orig.count("<sc-for"), tpl.count("<sc-for"), gone["<sc-for"]))
# le bouton de reinitialisation est compte dans les coupes puis replace : net nul
ck(tpl.count("<button") == orig.count("<button") - gone["<button"] + 1,
   "%d -> %d boutons (attendu -%d puis +1)"
   % (orig.count("<button"), tpl.count("<button"), gone["<button"]))
# -- les correctifs precedents sont intacts
ck(tpl.count("'kerma_trip'") == 1 and tpl.count("{{ listRows }}") == 1
   and tpl.count("{{ it.qtyPlus }}") == 1 and tpl.count("{{ hasPriceTracker }}") == 1,
   "un correctif precedent a bouge")
ck(tpl.count("{{ !") == 0, "une liaison avec une negation est revenue")

lines[idx] = json.dumps(tpl).replace("/", "\\/") + "</script>\n"
open(path, "w", encoding="utf-8").write("".join(lines))

chk = next(l for l in open(path, encoding="utf-8").read().split("\n")
           if l.strip().startswith('"<!DOCTYPE'))
assert json.JSONDecoder().raw_decode(chk.strip())[0] == tpl, "ECHEC: aller-retour JSON"
n = open(path, encoding="utf-8").read().count("</script>")
assert n == 4, "ECHEC: %d </script> au lieu de 4" % n
print("OK - salut sans initiale, action de compte sur le profil, deux blocs morts en moins")
