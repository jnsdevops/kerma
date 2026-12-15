"""KERMA — la liste du foyer survit a une coupure, et Kerma dit quand il ne
sait pas.

LE DEFAUT, MESURE EN FAISANT TOURNER LA VRAIE APPLICATION SANS BACKEND.

Quatre appels au serveur echouent au demarrage. L'ecran n'en dit rien :

    Good morning, Voisin
    Today's list · 0 items

La cause est la meme ligne, repetee dans chaque chargeur :

    loadList:    if (!resp.ok) return;
    loadProfile: if (!r.ok) return;
    loadTrips:   if (!r.ok) return;
    loadStock:   catch(e) { console.warn('kerma:stockPredict', e); }

Chaque echec est silencieux. Et la liste n'a AUCUNE copie locale : les seules
cles persistees sont kerma_session, kerma_onboarded, kerma_pending_join,
kerma_trail, kerma_lang et kerma_trip. Il n'existe pas de kerma_list.

CE QUE CA DONNE DANS UNE ALLEE DE RALPHS.

Le foyer ouvre Kerma avec deux barres de reseau. loadList echoue. Il lit
« Today's list · 0 items ». Sa liste de courses semble avoir disparu, et rien
ne lui dit que c'est le reseau. Il retape ses articles, ou il renonce.

C'est exactement la situation que le produit existe pour servir, et c'est
celle ou il se tait.

Il y a aussi une asymetrie a corriger : depuis b42d765 la COURSE survit a une
coupure, mais la LISTE non. C'est a l'envers.

CE QUE FAIT CE CORRECTIF.

**1. Une copie locale de la liste.** Ecrite a chaque `_queueSave` — le chemin
existe deja — et restauree au demarrage, avant que le serveur reponde.

Regle de preseance, volontairement sans fusion : **la copie locale ne sert
qu'a combler le silence.** Des que le serveur repond, il fait foi et le
drapeau tombe. Aucune semantique de fusion, donc aucun risque qu'une copie
perimee ecrase une liste faite sur un autre appareil.

Un seul ecart a cette regle, assume : si le serveur repond et ne porte
AUCUNE liste alors que l'appareil en portait une, on garde celle du foyer et
on la renvoie. Perdre une liste est pire que d'en ressusciter une.

Memes garde-fous que pour la course : controle de compte, ecriture
enveloppee (navigation privee, quota plein), et une borne de taille.

**2. Un etat honnete.** Quand un chargement echoue, une ligne sous le compte
d'articles :

    Couldn't reach Kerma — showing what's on this device.

ou, si l'appareil ne porte rien non plus :

    Couldn't reach Kerma — your list may not be up to date.

C'est le principe fondateur du projet applique au cas que personne n'avait
regarde : afficher « 0 items » quand la verite est « je ne sais pas » est
exactement ce que « aucun chiffre invente » interdit.

CE QUI N'EST PAS DEDANS.

loadStock, loadProfile et loadTrips se taisent toujours. Leurs ecrans ont
deja des etats vides honnetes, et aucun d'eux ne fait croire au foyer qu'il
a perdu quelque chose. La liste etait le cas urgent.

    python3 fix_list.py index.html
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


# --- 1. deux drapeaux dans l'etat initial ---
tpl = swap(tpl,
           "    checked: {},\n"
           "    tripExpected: [], tripExpectedTotal: null,\n",
           "    checked: {},\n"
           "    tripExpected: [], tripExpectedTotal: null,\n"
           "    // listFromDevice : la liste affichee vient de la copie locale et\n"
           "    // s'effacera devant le serveur. listOffline : un chargement a\n"
           "    // echoue, et l'ecran doit le dire au lieu d'afficher « 0 items ».\n"
           "    listFromDevice: false, listOffline: false,\n",
           "drapeaux dans l'etat initial")

# --- 2. la copie locale ---
tpl = swap(tpl,
           "  // Enregistrer a chaque frappe saturerait le reseau : on attend une pause.\n"
           "  _queueSave = () => {\n"
           "    clearTimeout(this._saveTimer);\n",
           "  _LIST_KEY = 'kerma_list';\n"
           "  // La liste vit sur le serveur. Quand il ne repond pas, l'ecran affichait\n"
           "  // « 0 items » et un foyer en rayon croyait sa liste perdue. Cette copie\n"
           "  // ne sert qu'a combler ce silence : des que le serveur repond, il fait foi.\n"
           "  _saveListLocal = () => {\n"
           "    try {\n"
           "      if (!this.state.session) return;\n"
           "      localStorage.setItem(this._LIST_KEY, JSON.stringify({\n"
           "        v: 1, ts: Date.now(), u: this._tripOwner(),\n"
           "        items: (this.state.items || []).slice(0, 200),\n"
           "      }));\n"
           "    } catch(e) { /* navigation privee, quota plein : on n'en meurt pas */ }\n"
           "  };\n"
           "  _restoreListLocal = () => {\n"
           "    try {\n"
           "      const raw = localStorage.getItem(this._LIST_KEY);\n"
           "      if (!raw) return;\n"
           "      const d = JSON.parse(raw);\n"
           "      if (!d || d.v !== 1 || !Array.isArray(d.items) || !d.items.length) return;\n"
           "      // La liste d'un foyer ne se restaure jamais chez un autre.\n"
           "      if (d.u && d.u !== this._tripOwner()) return;\n"
           "      if ((this.state.items || []).length) return;\n"
           "      this.setState({ items: d.items.map(it => this._clean(it)),\n"
           "                      listFromDevice: true });\n"
           "    } catch(e) {}\n"
           "  };\n"
           "  // Enregistrer a chaque frappe saturerait le reseau : on attend une pause.\n"
           "  // La copie locale, elle, est immediate : elle ne coute rien et une\n"
           "  // fermeture entre la frappe et l'envoi ne doit rien emporter.\n"
           "  _queueSave = () => {\n"
           "    this._saveListLocal();\n"
           "    clearTimeout(this._saveTimer);\n",
           "methodes de copie locale")

# --- 3. loadList dit quand il ne sait pas ---
tpl = swap(tpl,
           "      if (!resp.ok) return;\n"
           "      const data = await resp.json();\n"
           "      const saved = (data.list && Array.isArray(data.list.items))"
           " ? data.list.items : null;\n"
           "      // Ne jamais ecraser une liste en cours de saisie par une version serveur\n"
           "      // plus ancienne : au demarrage seulement.\n"
           "      if (saved && saved.length && !(this.state.items||[]).length) {\n",
           "      // Un echec silencieux affichait « 0 items » a un foyer dont la liste\n"
           "      // existe : il croyait l'avoir perdue. On le dit.\n"
           "      if (!resp.ok) { this.setState({ listOffline:true }); return; }\n"
           "      const data = await resp.json();\n"
           "      const saved = (data.list && Array.isArray(data.list.items))"
           " ? data.list.items : null;\n"
           "      const fromDevice = this.state.listFromDevice;\n"
           "      // Ne jamais ecraser une liste en cours de saisie par une version serveur\n"
           "      // plus ancienne : au demarrage seulement. La copie de l'appareil, elle,\n"
           "      // s'efface devant le serveur : elle ne comblait qu'un silence.\n"
           "      if (saved && saved.length"
           " && (!(this.state.items||[]).length || fromDevice)) {\n",
           "entree de loadList")

tpl = swap(tpl,
           "        const clean = this._mergeItems(saved.map(it => this._clean(it)));\n"
           "        this.setState({ items: clean }, () => this._queueSave());\n"
           "      }\n"
           "    } catch(e) { console.warn('kerma:loadList', e); }\n",
           "        const clean = this._mergeItems(saved.map(it => this._clean(it)));\n"
           "        this.setState({ items: clean, listFromDevice:false, listOffline:false },\n"
           "                      () => this._queueSave());\n"
           "      } else {\n"
           "        // Le serveur a repondu : plus de doute a afficher. S'il ne porte\n"
           "        // aucune liste alors que l'appareil en portait une, on garde celle\n"
           "        // du foyer et on la renvoie : perdre une liste est pire que d'en\n"
           "        // ressusciter une.\n"
           "        this.setState({ listOffline:false, listFromDevice:false },\n"
           "                      () => { if (fromDevice) this._queueSave(); });\n"
           "      }\n"
           "    } catch(e) { this.setState({ listOffline:true });"
           " console.warn('kerma:loadList', e); }\n",
           "sortie de loadList")

# --- 4. restaurer avant que le serveur reponde ---
tpl = swap(tpl,
           "    if (this.state.session) { this.loadList();",
           "    // Avant tout appel : si le reseau manque, le foyer doit quand meme\n"
           "    // voir sa liste plutot qu'un ecran qui annonce zero article.\n"
           "    if (this.state.session) { this._restoreListLocal(); this.loadList();",
           "restauration au montage")

# --- 5. le message, calcule une fois ---
tpl = swap(tpl,
           "    const myListCount = items.length + (items.length === 1 ? ' item' : ' items');\n",
           "    const myListCount = items.length + (items.length === 1 ? ' item' : ' items');\n"
           "    // Ne jamais laisser « 0 items » passer pour une liste vide quand la\n"
           "    // verite est « je ne sais pas ».\n"
           "    const showOfflineNote = !!s.listOffline;\n"
           "    const offlineNote = items.length\n"
           "      ? 'Couldn\u2019t reach Kerma \u2014 showing what\u2019s on this device.'\n"
           "      : 'Couldn\u2019t reach Kerma \u2014 your list may not be up to date.';\n",
           "calcul du message hors ligne")

tpl = swap(tpl,
           "      addTabs, commonItems, recentSuggest, hasRecentSuggest, myListCount,"
           " savedProducts,\n",
           "      addTabs, commonItems, recentSuggest, hasRecentSuggest, myListCount,"
           " savedProducts,\n"
           "      showOfflineNote, offlineNote,\n",
           "cles dans la charge")

# --- 6. la ligne sous le compte d'articles ---
tpl = swap(tpl,
           "{{ myListCount }}</span>\n"
           "          </button>\n",
           "{{ myListCount }}</span>\n"
           "          </button>\n"
           '          <sc-if value="{{ showOfflineNote }}" '
           'hint-placeholder-val="{{ false }}">\n'
           '            <div style="font-size:12.5px;font-weight:600;color:#C9912B;'
           'margin:8px 4px 0;line-height:1.4">{{ offlineNote }}</div>\n'
           "          </sc-if>\n",
           "ligne sous le compte d'articles")


# --- garde-fous ---
def ck(cond, msg):
    if not cond:
        die(msg)


ck(tpl.count("_LIST_KEY") == 3, "%d references a _LIST_KEY (attendu 3)" % tpl.count("_LIST_KEY"))
ck(tpl.count("'kerma_list'") == 1, "la cle locale n'est pas posee une fois")
ck(tpl.count("_saveListLocal") == 2, "%d references a _saveListLocal (attendu 2)"
   % tpl.count("_saveListLocal"))
ck(tpl.count("_restoreListLocal") == 2, "%d references a _restoreListLocal (attendu 2)"
   % tpl.count("_restoreListLocal"))
# -- la copie locale ne se restaure jamais chez un autre foyer
ck(tpl.count("d.u !== this._tripOwner()") == 1, "le controle de compte manque")
ck(tpl.count(".slice(0, 200)") == 1, "la borne de taille manque")
# -- le drapeau traverse l'etat, loadList et le rendu
ck(tpl.count("listFromDevice") == 6, "%d references a listFromDevice (attendu 6)"
   % tpl.count("listFromDevice"))
ck(tpl.count("listOffline") == 7, "%d references a listOffline (attendu 7)"
   % tpl.count("listOffline"))
ck(tpl.count("{{ showOfflineNote }}") == 1 and tpl.count("{{ offlineNote }}") == 1,
   "le message n'est pas lie une seule fois")
ck(tpl.count("Couldn\u2019t reach Kerma") == 2, "les deux formulations ne sont pas posees")
ck(tpl.count("if (!resp.ok) { this.setState({ listOffline:true }); return; }") == 1,
   "l'echec de chargement reste silencieux")
# -- le reste de la liste est intact
for need in ["{{ myListCount }}", "{{ listRows }}", "{{ hasListRows }}", "{{ openType }}",
             "saveList", "_mergeItems", "_queueSave", "'kerma_trip'", "_restoreTrip"]:
    ck(tpl.count(need) >= orig.count(need), "%s a perdu des occurrences" % need)
ck(tpl.count("_queueSave") == orig.count("_queueSave") + 1,
   "%d -> %d _queueSave (attendu +1)" % (orig.count("_queueSave"), tpl.count("_queueSave")))
# -- structure : une condition de plus, un div de plus
ck(tpl.count("<sc-if") == orig.count("<sc-if") + 1
   and tpl.count("</sc-if>") == orig.count("</sc-if>") + 1,
   "%d -> %d <sc-if> (attendu +1)" % (orig.count("<sc-if"), tpl.count("<sc-if")))
ck(tpl.count("<div") == orig.count("<div") + 1
   and tpl.count("</div>") == orig.count("</div>") + 1,
   "%d -> %d <div> (attendu +1)" % (orig.count("<div"), tpl.count("<div")))
ck(tpl.count("<button") == orig.count("<button"), "le nombre de boutons a change")
ck(tpl.count("<sc-for") == orig.count("<sc-for"), "le nombre de <sc-for> a change")
# -- les correctifs precedents sont intacts
ck(tpl.count("authRemember: true") == 1 and tpl.count("!data.access_token") == 1
   and tpl.count("{{ isSignup }}") == 1, "le correctif d'authentification a bouge")
ck(tpl.count("{{ !") == 0, "une liaison avec une negation est revenue")

lines[idx] = json.dumps(tpl).replace("/", "\\/") + "</script>\n"
open(path, "w", encoding="utf-8").write("".join(lines))

chk = next(l for l in open(path, encoding="utf-8").read().split("\n")
           if l.strip().startswith('"<!DOCTYPE'))
assert json.JSONDecoder().raw_decode(chk.strip())[0] == tpl, "ECHEC: aller-retour JSON"
n = open(path, encoding="utf-8").read().count("</script>")
assert n == 5, "ECHEC: %d </script> au lieu de 5" % n
print("OK - la liste survit a une coupure, et Kerma dit quand il ne sait pas")
