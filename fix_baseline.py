"""KERMA — la course restauree retrouve ce que Kerma avait promis.

LE DEFAUT, ET IL VIENT DE MON PROPRE CORRECTIF.

`b42d765` fait survivre la course a une mise en veille : articles coches,
magasin, total, ecran. J'avais volontairement exclu le plan tarife
(`storeComparison`) du stockage, au motif qu'il « peut etre volumineux ».

Mais c'est exactement ce plan que la verification du ticket consulte :

    const best = (this.state.storeComparison||[]).filter(x => x.priced !== false)[0];
    const expected = ((best && best.lines) || [])
      .filter(l => l && l.found)
      .map(l => ({ name: l.name, price: l.price, qty: l.qty }));

Donc, dans le scenario precis pour lequel la persistance a ete ecrite — le
telephone evince l'onglet pendant les vingt-cinq minutes en magasin — la
course se restaure, le foyer finit ses achats, scanne son ticket… et
`expected` est vide. `/v1/receipt/reconcile` ne recoit rien a comparer.

A l'ecran, le resultat est honnete mais vide de sens :

    You paid  $82.40        I said  —

Chaque ligne du ticket revient en `unplanned`, `expected_total` est nul, et
la mesure — la seule raison d'etre du produit — n'a pas lieu. La course est
sauvee, la mesure est perdue. C'etait un demi-correctif.

CE QUE FAIT CELUI-CI.

On ne persiste pas le plan entier : on persiste **le releve que la
reconciliation consomme**, et rien d'autre. Nom, prix, quantite, par ligne
trouvee, plus le sous-total attendu. Pour douze articles, environ un
kilo-octet — mon « peut etre volumineux » etait une paresse.

Et ce n'est pas seulement plus petit, c'est plus juste. La comparaison doit
porter sur ce que Kerma a annonce **au moment ou le foyer est parti au
magasin**, pas sur un plan retarife une heure plus tard. Les prix bougent ;
la promesse, non. Figer le releve au depart est la bonne semantique, pas un
pis-aller.

  1. `_saveTrip` enregistre `expected` (60 lignes au maximum, par securite)
     et `expectedTotal`.
  2. `_restoreTrip` les remet dans l'etat, sous `tripExpected` et
     `tripExpectedTotal`.
  3. `_readReceipt` prend le plan vivant s'il existe, et retombe sur le
     releve restaure sinon.

Le cas nominal — aucune eviction — passe par le plan vivant, exactement
comme aujourd'hui. Rien ne change pour lui.

    python3 fix_baseline.py index.html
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


# --- 1. un releve unique, lu par la sauvegarde et par la verification ---
tpl = swap(tpl,
           "  _saveTrip = () => {\n",
           "  // Ce que Kerma a annonce au depart pour le magasin retenu : nom, prix,\n"
           "  // quantite, par ligne trouvee. C'est le seul morceau du plan que la\n"
           "  // reconciliation du ticket consomme, et la comparaison doit porter sur\n"
           "  // la promesse faite au depart, pas sur un plan retarife plus tard.\n"
           "  _expectedFromPlan = () => {\n"
           "    const best = (this.state.storeComparison || [])\n"
           "      .filter(x => x && x.priced !== false)[0];\n"
           "    const rows = ((best && best.lines) || [])\n"
           "      .filter(l => l && l.found)\n"
           "      .slice(0, 60)\n"
           "      .map(l => ({ name: l.name, price: l.price, qty: l.qty }));\n"
           "    const total = (best && best.items != null) ? Number(best.items) : null;\n"
           "    return { rows, total };\n"
           "  };\n"
           "  _saveTrip = () => {\n",
           "definition du releve attendu")

# --- 2. la sauvegarde emporte le releve ---
tpl = swap(tpl,
           "        store: this._tripStore || '',\n"
           "        total: Number(this._tripTotal) || 0,\n"
           "      }));\n",
           "        store: this._tripStore || '',\n"
           "        total: Number(this._tripTotal) || 0,\n"
           "        // Sans cela, une course restauree arrive au ticket sans rien\n"
           "        // a comparer : la course survit, la mesure est perdue.\n"
           "        expected: _exp.rows,\n"
           "        expectedTotal: _exp.total,\n"
           "      }));\n",
           "contenu de la sauvegarde")

tpl = swap(tpl,
           "      const s = this.state;\n"
           "      if (s.screen !== 'shop') return;\n",
           "      const s = this.state;\n"
           "      if (s.screen !== 'shop') return;\n"
           "      const _exp = this._expectedFromPlan();\n",
           "calcul du releve a la sauvegarde")

# --- 3. la restauration le remet dans l'etat ---
tpl = swap(tpl,
           "        recStoreSeen: t.recStoreSeen || '',\n",
           "        recStoreSeen: t.recStoreSeen || '',\n"
           "        tripExpected: Array.isArray(t.expected) ? t.expected : [],\n"
           "        tripExpectedTotal: (t.expectedTotal != null) ? t.expectedTotal : null,\n",
           "restauration du releve")

# --- 4. la verification retombe sur le releve restaure ---
tpl = swap(tpl,
           "        // 2) Ce que Kerma avait annonce, article par article.\n"
           "        const best = (this.state.storeComparison||[]).filter("
           "x => x.priced !== false)[0];\n"
           "        const expected = ((best && best.lines) || [])\n"
           "          .filter(l => l && l.found)\n"
           "          .map(l => ({ name: l.name, price: l.price, qty: l.qty }));\n",
           "        // 2) Ce que Kerma avait annonce, article par article. Le plan\n"
           "        // vivant d'abord ; s'il a disparu avec l'onglet, le releve fige\n"
           "        // au depart pour le magasin.\n"
           "        const _live = this._expectedFromPlan();\n"
           "        const expected = _live.rows.length\n"
           "          ? _live.rows\n"
           "          : (this.state.tripExpected || []);\n"
           "        const expectedTotal = _live.rows.length\n"
           "          ? _live.total\n"
           "          : (this.state.tripExpectedTotal != null\n"
           "              ? this.state.tripExpectedTotal : null);\n",
           "lecture du releve a la verification")

tpl = swap(tpl,
           "            receipt: lines, expected,\n"
           "            expected_total: (best && best.items) || null,\n",
           "            receipt: lines, expected,\n"
           "            expected_total: expectedTotal,\n",
           "envoi du sous-total attendu")

# --- 5. les deux cles existent des le depart ---
tpl = swap(tpl,
           "    checked: {},\n",
           "    checked: {},\n"
           "    tripExpected: [], tripExpectedTotal: null,\n",
           "etat initial du releve")


# --- garde-fous, en deltas ---
def ck(cond, msg):
    if not cond:
        die(msg)


# -- le releve est defini une fois et lu aux deux endroits
ck(tpl.count("_expectedFromPlan = () => {") == 1, "le releve n'est pas defini une fois")
ck(tpl.count("this._expectedFromPlan()") == 2,
   "%d appels au releve (attendu 2 : sauvegarde et verification)"
   % tpl.count("this._expectedFromPlan()"))
# -- plus aucune lecture directe du plan dans la verification
ck(tpl.count("storeComparison") == orig.count("storeComparison"),
   "le nombre de lectures du plan a change")
ck("(best && best.items) || null" not in tpl, "l'ancien sous-total attendu subsiste")
ck(tpl.count("expected_total: expectedTotal") == 1, "le sous-total attendu n'est pas envoye")
# tripExpected est un prefixe de tripExpectedTotal : on compte des motifs
# qui ne se recouvrent pas, sinon le garde-fou se trompe tout seul.
for k, n in [("tripExpected:", 2), ("tripExpectedTotal:", 2),
             ("state.tripExpected ", 1), ("state.tripExpectedTotal ", 2)]:
    ck(tpl.count(k) == n, "%d occurrences de « %s » (attendu %d)"
       % (tpl.count(k), k, n))
ck(tpl.count("expected: _exp.rows") == 1, "la sauvegarde ne porte pas le releve")
ck(tpl.count("expectedTotal: _exp.total") == 1, "la sauvegarde ne porte pas le sous-total")
ck(tpl.count("const _exp = this._expectedFromPlan();") == 1,
   "le releve n'est pas calcule a la sauvegarde")
ck(tpl.count(".slice(0, 60)") == 1, "la borne de taille n'est pas posee")
# -- la persistance de la course est intacte par ailleurs
ck(tpl.count("'kerma_trip'") == 1 and tpl.count("_restoreTrip") == 2
   and tpl.count("_saveTrip") == 3 and tpl.count("_clearTrip") == 7,
   "la persistance de la course a bouge")
ck(tpl.count("v: 1,") == 1, "la version de l'enregistrement a bouge")
# -- la chaine de fin de course est intacte
for need in ["{{ finishTrip }}", "{{ verifyReceipt }}", "{{ skipVerify }}",
             "{{ finishVerified }}", "/v1/receipt/scan", "/v1/receipt/reconcile",
             "{{ recPaid }}", "{{ recExpected }}", "{{ recGap }}", "{{ recLines }}"]:
    ck(tpl.count(need) == orig.count(need), "%s a bouge" % need)
# -- rien n'a bouge dans le balisage
for t in ["<div", "</div>", "<sc-if", "</sc-if>", "<sc-for", "<button", "<span"]:
    ck(tpl.count(t) == orig.count(t), "le nombre de %s a change" % t)
ck(tpl.count("{{ listRows }}") == 1 and tpl.count("{{ it.qtyPlus }}") == 1
   and tpl.count("{{ hasPriceTracker }}") == 1, "les correctifs precedents ont bouge")

lines[idx] = json.dumps(tpl).replace("/", "\\/") + "</script>\n"
open(path, "w", encoding="utf-8").write("".join(lines))

chk = next(l for l in open(path, encoding="utf-8").read().split("\n")
           if l.strip().startswith('"<!DOCTYPE'))
assert json.JSONDecoder().raw_decode(chk.strip())[0] == tpl, "ECHEC: aller-retour JSON"
n = open(path, encoding="utf-8").read().count("</script>")
assert n == 4, "ECHEC: %d </script> au lieu de 4" % n
print("OK - une course restauree retrouve ce que Kerma avait promis")
