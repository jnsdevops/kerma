"""KERMA — la course en cours survit a une mise en veille.

CE QUI SE PASSE AUJOURD'HUI. Quatre cles seulement sont persistees :
kerma_session, kerma_pending_join, kerma_trail, kerma_onboarded. La liste,
elle, est sauvee cote serveur. Mais la COURSE EN COURS n'existe que dans la
memoire de l'onglet : `checked` (les articles coches en rayon), `screen`,
`_tripStore`, `_tripTotal`, `pendingSaved`.

Un foyer passe vingt-cinq minutes en magasin. Le telephone se verrouille,
l'onglet est evince sous pression memoire — comportement normal sur mobile.
A la reouverture : ecran d'accueil, cases decochees, plan perdu.

C'est la cause la plus probable d'echec de la premiere course reelle, celle
dont depend toute la boucle de mesure. Et c'est le correctif le moins cher
du fichier.

CE QUE FAIT CE CORRECTIF.

  1. `_saveTrip` ecrit un enregistrement compact dans kerma_trip des que
     l'ecran de courses est actif. Il porte l'identite du compte : la course
     d'un foyer ne se restaure jamais chez un autre.
  2. `_restoreTrip`, au demarrage, remet l'ecran, les cases, le magasin et
     le total — si l'enregistrement a moins de 12 heures et appartient au
     compte connecte. Au-dela, il est jete : une course d'avant-hier n'est
     pas une course en cours.
  3. `_clearTrip` l'efface quand la course est enregistree.
  4. componentDidUpdate sauve a chaque changement d'etat pendant la course,
     donc a chaque case cochee. `pagehide` sauve une derniere fois quand
     l'onglet part — c'est la ceinture, componentDidUpdate etant les
     bretelles.

CE QUI N'EST PAS RESTAURE, ET POURQUOI. Le plan tarife (`storeComparison`,
`scn`) n'est pas ecrit : il peut etre volumineux et le stockage local est
borne. Les tuiles de contexte — trajet, carburant, heure d'arrivee —
retombent donc sur leur valeur honnete apres une restauration. Ce qui compte
survit : les articles, les cases, le magasin, et la possibilite de terminer
la course et de scanner le ticket.

L'ecriture est enveloppee : un navigateur en navigation privee, ou un quota
plein, ne doit jamais casser une course.

    python3 fix_resume.py index.html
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


# --- 1. les trois methodes, posees juste avant componentDidMount ---
METHODS = (
    "  // \u2550\u2550 LA COURSE EN COURS SURVIT A L'ONGLET \u2550\u2550\n"
    "  // Un foyer reste vingt-cinq minutes en magasin. Le telephone se\n"
    "  // verrouille, l'onglet est evince : sans ca, les cases cochees et le\n"
    "  // magasin retenu disparaissent au milieu d'un rayon.\n"
    "  _TRIP_KEY = 'kerma_trip';\n"
    "  _TRIP_MAX_AGE = 12 * 3600 * 1000;\n"
    "  _tripOwner(){\n"
    "    const s = this.state.session;\n"
    "    return (s && (s.email || s.id)) ? String(s.email || s.id) : '';\n"
    "  }\n"
    "  _saveTrip = () => {\n"
    "    try {\n"
    "      const s = this.state;\n"
    "      if (s.screen !== 'shop') return;\n"
    "      localStorage.setItem(this._TRIP_KEY, JSON.stringify({\n"
    "        v: 1,\n"
    "        ts: Date.now(),\n"
    "        // La course d'un foyer ne se restaure jamais chez un autre.\n"
    "        u: this._tripOwner(),\n"
    "        checked: s.checked || {},\n"
    "        pendingSaved: Number(s.pendingSaved) || 0,\n"
    "        tripShared: !!s.tripShared,\n"
    "        recStoreSeen: s.recStoreSeen || '',\n"
    "        store: this._tripStore || '',\n"
    "        total: Number(this._tripTotal) || 0,\n"
    "      }));\n"
    "    } catch(e) { /* navigation privee, quota plein : on n'en meurt pas */ }\n"
    "  };\n"
    "  _clearTrip = () => {\n"
    "    try { localStorage.removeItem(this._TRIP_KEY); } catch(e) {}\n"
    "  };\n"
    "  _restoreTrip = () => {\n"
    "    try {\n"
    "      const raw = localStorage.getItem(this._TRIP_KEY);\n"
    "      if (!raw) return;\n"
    "      const t = JSON.parse(raw);\n"
    "      if (!t || t.v !== 1) { this._clearTrip(); return; }\n"
    "      // Une course d'avant-hier n'est pas une course en cours.\n"
    "      if (!t.ts || (Date.now() - t.ts) > this._TRIP_MAX_AGE) { this._clearTrip(); return; }\n"
    "      if ((t.u || '') !== this._tripOwner()) { this._clearTrip(); return; }\n"
    "      this._tripStore = t.store || '';\n"
    "      this._tripTotal = Number(t.total) || 0;\n"
    "      this.setState({\n"
    "        screen: 'shop', flow: null,\n"
    "        checked: t.checked || {},\n"
    "        pendingSaved: Number(t.pendingSaved) || 0,\n"
    "        tripShared: !!t.tripShared,\n"
    "        recStoreSeen: t.recStoreSeen || '',\n"
    "      });\n"
    "      this._trail('trip restored: ' + (t.store || '?') + ' \u00b7 '\n"
    "        + Object.keys(t.checked || {}).length + ' marks');\n"
    "    } catch(e) { this._clearTrip(); }\n"
    "  };\n"
    "\n"
)
tpl = swap(tpl, "  componentDidMount(){", METHODS + "  componentDidMount(){",
           "debut de componentDidMount")

# --- 2. restauration au demarrage, derniere sauvegarde quand l'onglet part ---
tpl = swap(tpl,
           "    if (this.state.session) { this.loadList(); this.loadStock();"
           " this.loadProfile(); this.loadTrips(); this._consumeJoin(); }\n"
           "    try { window.addEventListener('popstate', this._handlePopState); }"
           " catch(e) {}\n",
           "    if (this.state.session) { this.loadList(); this.loadStock();"
           " this.loadProfile(); this.loadTrips(); this._consumeJoin();\n"
           "      this._restoreTrip(); }\n"
           "    try { window.addEventListener('popstate', this._handlePopState); }"
           " catch(e) {}\n"
           "    // componentDidUpdate sauve a chaque case cochee ; ceci est la\n"
           "    // derniere ecriture quand l'onglet est evince d'un coup.\n"
           "    try { window.addEventListener('pagehide', this._saveTrip); } catch(e) {}\n",
           "corps de componentDidMount")

# --- 3. sauvegarde continue pendant la course ---
tpl = swap(tpl,
           "  componentDidUpdate(prevProps, prevState){\n"
           "    try {\n",
           "  componentDidUpdate(prevProps, prevState){\n"
           "    // Pendant la course, chaque changement d'etat est ecrit : une\n"
           "    // case cochee en rayon ne doit jamais dependre de la survie de\n"
           "    // l'onglet.\n"
           "    try {\n"
           "      if (this.state.screen === 'shop') this._saveTrip();\n"
           "    } catch(e) {}\n"
           "    try {\n",
           "debut de componentDidUpdate")

# --- 4. la course enregistree n'est plus une course en cours ---
tpl = swap(tpl,
           "      flow:null, screen:'savings', checked:{}, items:[]\n"
           "    }));\n"
           "    this.toTop();\n",
           "      flow:null, screen:'savings', checked:{}, items:[]\n"
           "    }));\n"
           "    this._clearTrip();\n"
           "    this.toTop();\n",
           "fin de recordTrip")

tpl = swap(tpl,
           "      flow:null, screen:'savings', checked:{}\n"
           "    }));\n"
           "    this.toTop();\n",
           "      flow:null, screen:'savings', checked:{}\n"
           "    }));\n"
           "    this._clearTrip();\n"
           "    this.toTop();\n",
           "fin de _legacyDoneConfirm")


# --- garde-fous, en deltas ---
def ck(cond, msg):
    if not cond:
        die(msg)


ck(tpl.count("_saveTrip") == 3,
   "%d occurrences de _saveTrip au lieu de 3 (def + didUpdate + pagehide)"
   % tpl.count("_saveTrip"))
ck(tpl.count("_restoreTrip") == 2,
   "%d occurrences de _restoreTrip au lieu de 2" % tpl.count("_restoreTrip"))
ck(tpl.count("_clearTrip") == 7,
   "%d occurrences de _clearTrip au lieu de 7" % tpl.count("_clearTrip"))
ck(tpl.count("_TRIP_KEY") == 4,
   "%d occurrences de _TRIP_KEY au lieu de 4" % tpl.count("_TRIP_KEY"))
ck(tpl.count("_tripOwner") == 3,
   "%d occurrences de _tripOwner au lieu de 3" % tpl.count("_tripOwner"))
ck(tpl.count("'kerma_trip'") == 1, "la cle de stockage n'est pas posee une fois")
ck(tpl.count("localStorage.setItem") == orig.count("localStorage.setItem") + 1,
   "%d -> %d ecritures localStorage (attendu +1)"
   % (orig.count("localStorage.setItem"), tpl.count("localStorage.setItem")))
ck(tpl.count("localStorage.removeItem") == orig.count("localStorage.removeItem") + 1,
   "%d -> %d suppressions localStorage (attendu +1)"
   % (orig.count("localStorage.removeItem"), tpl.count("localStorage.removeItem")))
ck("(Date.now() - t.ts) > this._TRIP_MAX_AGE" in tpl, "l'expiration n'est pas posee")
ck("(t.u || '') !== this._tripOwner()" in tpl, "le controle de compte n'est pas pose")
ck(tpl.index("this.loadTrips(); this._consumeJoin();") < tpl.index("this._restoreTrip(); }"),
   "la restauration doit suivre le chargement de session")
ck(tpl.count("catch(e) { /* navigation privee") == 1,
   "l'ecriture n'est pas enveloppee")
ck(tpl.count("startShopping = (saved) =>") == 1, "startShopping a bouge")
ck(tpl.count("toggleCheck(id){") == 1, "toggleCheck a bouge")
ck(tpl.count("finishTrip = () =>") == 1, "finishTrip a bouge")
ck(tpl.count("componentDidMount(){") == 1 and tpl.count("componentDidUpdate(") == 1,
   "les crochets de cycle de vie ont bouge")
ck(tpl.count("screen:'savings', checked:{}") == orig.count("screen:'savings', checked:{}"),
   "les fins de course ont bouge")
ck(tpl.count("this.toTop();") == orig.count("this.toTop();"),
   "le nombre de remontees en haut de page a change")
ck(tpl.count("<sc-if") == orig.count("<sc-if")
   and tpl.count("<sc-for") == orig.count("<sc-for")
   and tpl.count("<div") == orig.count("<div")
   and tpl.count("<button") == orig.count("<button"),
   "le balisage a change alors que ce correctif ne le touche pas")
ck(tpl.count("{{ ") == orig.count("{{ "), "le nombre de liaisons a change")

lines[idx] = json.dumps(tpl).replace("/", "\\/") + "</script>\n"
open(path, "w", encoding="utf-8").write("".join(lines))

chk = next(l for l in open(path, encoding="utf-8").read().split("\n")
           if l.strip().startswith('"<!DOCTYPE'))
assert json.JSONDecoder().raw_decode(chk.strip())[0] == tpl, "ECHEC: aller-retour JSON"
n = open(path, encoding="utf-8").read().count("</script>")
assert n == 4, "ECHEC: %d </script> au lieu de 4" % n
print("OK - la course en cours survit a une mise en veille")
