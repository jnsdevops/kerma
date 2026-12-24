#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Instacart : transmettre la marque et le libelle reel.

Deux ecarts avec la spec officielle, trouves le 23/12 :

  - `name` sert de terme de recherche, `display_text` est ce que l'humain
    lit. Nous n'envoyions que `name` : la page Instacart affichait
    « ground beef » la ou le foyer avait demande 2 lb de 80/20.

  - `filters.brand_filters` existe et nous ne l'utilisions pas. Instacart
    choisissait donc la marque a la place du foyer : c'est le probleme de
    la moutarde de Dijon, deplace en ligne.

Et la table d'unites du front (lb -> lb, oz -> oz) envoyait des unites
qu'Instacart n'accepte pas : lb, oz, g et kg ne figurent pas dans sa
liste officielle, et une unite non supportee fait echouer l'appariement
des quantites. La liste blanche vit desormais cote backend, seul endroit
ou elle peut etre tenue a jour ; le poids reel survit dans display_text.
"""
import json
import sys

PATH = "index.html"

OLD_ROW = (
    "return { name:i.name, glyph:this.gl(i.name), qty:i.qty,\n"
    "        sub: (l && l.matched_name) ? l.matched_name : i.aisle,"
)
NEW_ROW = (
    "return { name:i.name, glyph:this.gl(i.name), qty:i.qty,\n"
    "        // Ce que le moteur a reellement retenu, porte jusqu'a\n"
    "        // Instacart : l'unite du besoin, la marque choisie, et le\n"
    "        // libelle que l'humain doit lire. L'ecran n'en affiche\n"
    "        // aucun ; ils ne servent qu'au passage de relais.\n"
    "        unit: i.unit || 'ct',\n"
    "        brand: (o && o.brand) || (l && l.brand) || '',\n"
    "        display: (l && l.matched_name) || '',\n"
    "        sub: (l && l.matched_name) ? l.matched_name : i.aisle,"
)

OLD_MAP = (
    "    const UNIT = { lb: 'lb', oz: 'oz', ct: 'each' };\n"
)
NEW_MAP = ""

OLD_ITEMS = (
    "            items: (rows || []).filter(o => o && o.name).map(o => ({\n"
    "              name: String(o.name),\n"
    "              qty: Number(o.qty) || 1,\n"
    "              unit: UNIT[String(o.unit || 'ct').toLowerCase()] || 'each',\n"
    "            })),"
)
NEW_ITEMS = (
    "            items: (rows || []).filter(o => o && o.name).map(o => ({\n"
    "              name: String(o.name),\n"
    "              qty: Number(o.qty) || 1,\n"
    "              // lb, oz, g et kg ne sont pas des unites Instacart. La\n"
    "              // liste blanche est cote backend ; on envoie l'unite\n"
    "              // telle quelle et il la ramene a `each` si besoin.\n"
    "              unit: String(o.unit || 'each'),\n"
    "              // Ce que l'humain lira sur leur page. A defaut du\n"
    "              // libelle du moteur, on le compose a partir de ce que\n"
    "              // le foyer a demande - sans rien inventer.\n"
    "              display_text: String(o.display || '').trim() || (function () {\n"
    "                var q = Number(o.qty) || 1;\n"
    "                var u = String(o.unit || '').toLowerCase();\n"
    "                var n = String(o.name);\n"
    "                if (u && u !== 'ct' && u !== 'each') { return q + ' ' + u + ' ' + n; }\n"
    "                return q > 1 ? (q + ' ' + n) : n;\n"
    "              })(),\n"
    "              brand: String(o.brand || ''),\n"
    "            })),"
)

EDITS = [("ligne onlineItems", OLD_ROW, NEW_ROW),
         ("table d'unites du front", OLD_MAP, NEW_MAP),
         ("corps envoye a create-list", OLD_ITEMS, NEW_ITEMS)]


def main() -> int:
    raw = open(PATH, encoding="utf-8").read()
    start = raw.index('"<!DOCTYPE')
    doc, end = json.JSONDecoder().raw_decode(raw[start:])
    end += start

    for label, old, new in EDITS:
        n = doc.count(old)
        if n != 1:
            print(f"ERREUR: ancre « {label} » trouvee {n} fois - RIEN MODIFIE")
            return 1
        doc = doc.replace(old, new)

    out = raw[:start] + json.dumps(doc).replace("/", "\\/") + raw[end:]
    open(PATH, "w", encoding="utf-8").write(out)
    for label, _, _ in EDITS:
        print(f"OK  {label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
