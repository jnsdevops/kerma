#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Le chat doit pouvoir porter une marque.

Capture du 24/12 au matin : Jean Noel tape six articles dont cinq avec
une marque explicite - Kroger, Grey Poupon, Skippy, Simple Truth, Heinz.
Astride repond « I can't set brands from here, so pick those on the
product cards », et la liste ne retient que « vinegar, Dijon mustard,
peanut butter, milk, ketchup ».

Elle ne se trompait pas : aucun de ses outils ne portait de marque. Le
backend en a maintenant deux - un champ brand sur propose_items, et un
outil set_brand pour les articles deja en liste. Ce patch fait le reste
du chemin cote ecran.

Tout le travail sur les marques - registre des distributeurs, niveaux de
flexibilite, arbitrage - est en aval de ce point. Tant que la marque
tombe a la porte, rien de cela n'est atteignable depuis le chat, qui est
pourtant la porte unique du produit.
"""
import json
import sys

PATH = "index.html"

OLD_APPLY = (
        "        } else if (c.op === 'qty') {\n"
        "          items = items.map(it => (K(it.name) === k)\n"
        "            ? Object.assign({}, it, { qty: c.qty, unit: c.unit || it.unit })\n"
        "            : it);\n"
        "        }"
)
NEW_APPLY = (
        "        } else if (c.op === 'qty') {\n"
        "          items = items.map(it => (K(it.name) === k)\n"
        "            ? Object.assign({}, it, { qty: c.qty, unit: c.unit || it.unit })\n"
        "            : it);\n"
        "        } else if (c.op === 'brand') {\n"
        "          // Une marque nommee par le foyer est une consigne. Vide,\n"
        "          // elle efface : il reprend son silence et le moteur\n"
        "          // redevient libre de proposer un equivalent.\n"
        "          items = items.map(it => (K(it.name) === k)\n"
        "            ? Object.assign({}, it, { brand: c.brand || '' })\n"
        "            : it);\n"
        "        }"
)

OLD_LABEL = (
        "        changeList: (m.changes || []).map(c => ({\n"
        "          text: (c.op === 'remove')\n"
        "            ? ('Remove ' + c.name)\n"
        "            : (c.name + ' \\u2192 ' + c.qty + (c.unit ? (' ' + c.unit) : '')),\n"
        "          color: (c.op === 'remove') ? '#A33A2C' : '#0A2B20',\n"
        "        })),"
)
NEW_LABEL = (
        "        changeList: (m.changes || []).map(c => ({\n"
        "          text: (c.op === 'remove')\n"
        "            ? ('Remove ' + c.name)\n"
        "            : (c.op === 'brand')\n"
        "              ? (c.brand ? (c.name + ' \\u2192 ' + c.brand)\n"
        "                         : (c.name + ' \\u2192 any brand'))\n"
        "              : (c.name + ' \\u2192 ' + c.qty + (c.unit ? (' ' + c.unit) : '')),\n"
        "          color: (c.op === 'remove') ? '#A33A2C' : '#0A2B20',\n"
        "        })),"
)

OLD_ADD = (
        "        next = this._mergeItems([...next, this.build(r.name, r.qty || 1, true)]);"
)
NEW_ADD = (
        "        // La marque voyage avec l'article, et seulement si le foyer\n"
        "        // l'a nommee. Sans cette ligne, « Grey Poupon Dijon mustard »\n"
        "        // arrivait dans la liste comme « Dijon mustard » tout court.\n"
        "        const built = this.build(r.name, r.qty || 1, true);\n"
        "        if (r.brand) { built.brand = String(r.brand); }\n"
        "        next = this._mergeItems([...next, built]);"
)

# (libelle, ancien, nouveau, nombre d'occurrences attendu). Le dernier
# apparait deux fois : acceptChatProposed pour le fil de discussion, et
# acceptProposed pour l'ancienne voie. Les deux ajoutent des articles
# proposes, donc les deux doivent porter la marque.
EDITS = [("application du changement de marque", OLD_APPLY, NEW_APPLY, 1),
         ("libelle du changement", OLD_LABEL, NEW_LABEL, 1),
         ("marque portee par l'article ajoute", OLD_ADD, NEW_ADD, 2)]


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
