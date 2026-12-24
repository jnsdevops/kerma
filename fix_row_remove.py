#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Supprimer un article sans quitter la liste.

La fonction existait deja, mais sur l'ecran de detail : il fallait taper
le nom de l'article, puis chercher un bouton rouge tout en bas. Depuis la
liste elle-meme, rien. Jean Noel le signale depuis le 15 decembre.

Et le bouton moins, pendant ce temps, etait un controle mort : a la
quantite plancher il se grisait et ne faisait rien, par honnetete
d'affichage - « ne pas promettre une action qui n'arrivera pas ».

Les deux problemes se resolvent l'un par l'autre. Au plancher, le moins
ne descend plus : il retire. Le bouton passe au rouge pour annoncer qu'il
a change de sens, et une confirmation nommant l'article protege du tap
accidentel, parce que ce bouton servait jusqu'ici a autre chose.

Aucune mise en page touchee, aucun controle ajoute.
"""
import json
import sys

PATH = "index.html"

OLD_METHOD = (
    "removeActive(){ const id=this.state.activeId; "
    "this.setState(s=>({items:s.items.filter(i=>i.id!==id), flow:null}), this._queueSave); }"
)
NEW_METHOD = (
    "removeActive(){ const id=this.state.activeId; "
    "this.setState(s=>({items:s.items.filter(i=>i.id!==id), flow:null}), this._queueSave); }\n"
    "  // Depuis la liste, au plancher du compteur. Meme chemin que\n"
    "  // removeActive : on filtre et on laisse _queueSave porter le\n"
    "  // changement au serveur. On nomme l'article dans la question,\n"
    "  // parce que ce bouton servait jusqu'ici a baisser la quantite.\n"
    "  removeFromList = (id, name) => {\n"
    "    const what = String(name || 'this item');\n"
    "    if (!window.confirm('Remove ' + what + ' from your list?')) return;\n"
    "    this.setState(s => ({ items: s.items.filter(i => i.id !== id) }),\n"
    "                  this._queueSave);\n"
    "  };"
)

OLD_ROW = (
    "        // Au plancher, setQty ne peut plus descendre : le moins est\n"
    "        // grise pour ne pas promettre une action qui n'arrivera pas.\n"
    "        minusColor: ((Number(i.qty)||1) <= (i.step||1)) ? '#CFC9C1' : '#4A463F',\n"
    "        qtyMinus: () => this.setQty(i.id, -1),"
)
NEW_ROW = (
    "        // Au plancher, le moins ne descend plus : il retire. C'etait\n"
    "        // jusqu'ici un bouton grise qui ne faisait rien, pendant que\n"
    "        // la suppression dormait deux ecrans plus loin. Le rouge\n"
    "        // annonce le changement de sens, et removeFromList demande\n"
    "        // confirmation en nommant l'article.\n"
    "        minusColor: ((Number(i.qty)||1) <= (i.step||1)) ? '#C0392B' : '#4A463F',\n"
    "        qtyMinus: () => (((Number(i.qty)||1) <= (i.step||1))\n"
    "          ? this.removeFromList(i.id, i.name)\n"
    "          : this.setQty(i.id, -1)),"
)

EDITS = [("methode removeFromList", OLD_METHOD, NEW_METHOD, 1),
         ("moins de la ligne", OLD_ROW, NEW_ROW, 1)]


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
        doc = doc.replace(old, new)

    out = raw[:start] + json.dumps(doc).replace("/", "\\/") + raw[end:]
    open(PATH, "w", encoding="utf-8").write(out)
    for label, _, _, _ in EDITS:
        print(f"OK  {label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
