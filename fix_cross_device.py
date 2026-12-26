#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deux appareils, un seul compte : le serveur fait foi au retour.

Jean Noel, 26/12 : « j'ai l'application ouverte avec le meme compte sur
mon PC mais ce n'est pas actualise. J'ai supprime la liste sur mon
telephone mais sur le laptop ca existe toujours. »

Trois defauts se cumulaient.

1. Aucun rafraichissement n'existait. Ni au retour sur l'onglet, ni
   periodique : loadList ne tournait qu'au demarrage. Un onglet ouvert
   restait fige indefiniment.

2. loadList refuse d'ecraser une liste locale non vide. Au demarrage
   c'est juste - on ne detruit pas une saisie en cours avec une version
   serveur plus ancienne. Au retour sur l'onglet c'est l'inverse : le
   serveur est ce qui s'est passe depuis.

3. Le pire : quand le serveur ne porte PLUS de liste, l'appareil garde
   la sienne et la renvoie, « parce que perdre une liste est pire que
   d'en ressusciter une ». Cette regle protege d'un silence du reseau au
   demarrage. Sur un rafraichissement explicite elle fait exactement le
   contraire : le portable aurait ressuscite la liste que le telephone
   venait de vider, et l'aurait repoussee au serveur.

Un rafraichissement force dit donc la verite du serveur, liste vide
comprise. Il ne part jamais pendant une saisie - un enregistrement en
attente le bloque - et pas plus d'une fois toutes les huit secondes.

Ca ne resout pas tout : deux appareils qui editent en meme temps se
marcheront encore dessus, le dernier qui enregistre gagnant. Il faudra
une version de liste pour cela, et ca compte pour le partage familial.
Mais passer d'un appareil a l'autre - le cas reel, celui de tous les
jours - fonctionne.
"""
import json
import sys

PATH = "index.html"

OLD_SIG = "loadList = async () => {"
NEW_SIG = (
    "  // force : le foyer revient sur cet onglet et veut l'etat reel.\n"
    "  // Sans lui, loadList protege la saisie en cours et ne touche a\n"
    "  // rien - ce qu'il faut au demarrage, et le contraire de ce qu'il\n"
    "  // faut au retour.\n"
    "  loadList = async (force) => {"
)

OLD_COND = (
    "      if (saved && saved.length && (!(this.state.items||[]).length || fromDevice)) {"
)
NEW_COND = (
    "      if (saved && (force || (saved.length\n"
    "          && (!(this.state.items||[]).length || fromDevice)))) {"
)

OLD_ELSE = (
    "        this.setState({ listOffline:false, listFromDevice:false },\n"
    "                      () => { if (fromDevice) this._queueSav"
)
NEW_ELSE = (
    "        // Sur un rafraichissement explicite, une liste serveur vide est\n"
    "        // une information, pas un silence : le foyer vient de la vider\n"
    "        // ailleurs. La renvoyer ressusciterait ce qu'il a supprime.\n"
    "        this.setState({ listOffline:false, listFromDevice:false },\n"
    "                      () => { if (fromDevice && !force) this._queueSav"
)

OLD_MOUNT = "    this._initInstall();"
NEW_MOUNT = (
    "    // Deux appareils sur le meme compte restaient muets l'un pour\n"
    "    // l'autre. Au retour sur l'onglet, on redemande au serveur ce\n"
    "    // qui s'est passe pendant l'absence.\n"
    "    this._onWake = () => {\n"
    "      try {\n"
    "        if (document.visibilityState === 'hidden') { return; }\n"
    "        if (!this.state.session) { return; }\n"
    "        // Une saisie en attente d'enregistrement a la priorite : la\n"
    "        // recharger la perdrait.\n"
    "        if (this._saveTimer) { return; }\n"
    "        const now = Date.now();\n"
    "        if (now - (this._lastWake || 0) < 8000) { return; }\n"
    "        this._lastWake = now;\n"
    "        this.loadList(true);\n"
    "        this.loadStock();\n"
    "      } catch (e) { /* un rafraichissement rate ne casse rien */ }\n"
    "    };\n"
    "    document.addEventListener('visibilitychange', this._onWake);\n"
    "    window.addEventListener('focus', this._onWake);\n"
    "    this._initInstall();"
)

EDITS = [("signature de loadList", OLD_SIG, NEW_SIG, 1),
         ("condition d'ecrasement", OLD_COND, NEW_COND, 1),
         ("liste serveur vide", OLD_ELSE, NEW_ELSE, 1),
         ("reveil au retour sur l'onglet", OLD_MOUNT, NEW_MOUNT, 1)]


def main() -> int:
    raw = open(PATH, encoding="utf-8").read()
    start = raw.index('"<!DOCTYPE')
    doc, end = json.JSONDecoder().raw_decode(raw[start:])
    end += start

    for label, old, new, want in EDITS:
        n = doc.count(old)
        if n != want:
            print(f"ERREUR: ancre « {label} » trouvee {n} fois, {want} attendue"
                  " - RIEN MODIFIE")
            return 1
        doc = doc.replace(old, new, 1)

    out = raw[:start] + json.dumps(doc).replace("/", "\\/") + raw[end:]
    open(PATH, "w", encoding="utf-8").write(out)
    for label, _, _, _ in EDITS:
        print(f"OK  {label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
