#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dire OU trouver un produit que les enseignes comparees ne vendent pas.

Test du 25/12 : « I want to cook egwusi ». Astride propose les
ingredients, puis : « I could not get the shelf for "ground egusi" right
now. That means I have no prices for it, not that it is unavailable. »

La phrase est honnete, et elle s'arrete une marche trop tot. Kerma SAIT
ou se trouve l'egusi : availability.py porte une table de cuisines, et
« egusi » en est le premier mot africain. Il sait meme chercher le
commerce le plus proche via Google Places.

Mais cette route n'etait appelee que depuis l'ecran Home, et son
resultat s'affichait sur la liste. Le foyer devait donc quitter la
conversation et aller chercher l'information ailleurs - au moment precis
ou on venait de lui dire qu'il n'y avait rien.

La cale vide consulte desormais cette route pour le besoin concerne, et
repond dans le fil. On ne promet rien sur le prix ni sur le stock : on
dit le genre de commerce, son nom et son adresse, et on dit que ce
produit ne sera pas dans la comparaison.
"""
import json
import sys

PATH = "index.html"

OLD = (
    "    if (!rows.length) {\n"
    "      this._pushChat({ role: 'astride',\n"
    "        text: 'I could not get the shelf for \\u201C' + need + '\\u201D right now. '\n"
    "            + 'That means I have no prices for it, not that it is unavailable.' });\n"
    "      return;\n"
    "    }"
)
NEW = (
    "    if (!rows.length) {\n"
    "      // Avant de s'arreter la : Kerma sait peut-etre OU ce produit se\n"
    "      // trouve. availability porte une table de cuisines et cherche le\n"
    "      // commerce le plus proche. Elle n'etait consultee que depuis\n"
    "      // l'ecran Home, donc le foyer devait quitter la conversation au\n"
    "      // moment meme ou on lui disait qu'il n'y avait rien.\n"
    "      let where = '';\n"
    "      try {\n"
    "        const token2 = await this.getToken();\n"
    "        const g = this._geo || {};\n"
    "        const ar = await this._fetchT(this._RAILWAY + '/v1/products/availability', {\n"
    "          method: 'POST',\n"
    "          headers: { 'Authorization': 'Bearer ' + token2,\n"
    "                     'Content-Type': 'application/json' },\n"
    "          body: JSON.stringify({ items: [need],\n"
    "                                 lat: g.lat || null, lng: g.lng || null }),\n"
    "        });\n"
    "        if (ar.ok) {\n"
    "          const ad = await ar.json();\n"
    "          const sug = (ad && !ad.degraded && (ad.suggestions || [])[0]) || null;\n"
    "          const pl = sug && sug.place;\n"
    "          if (pl && pl.name) {\n"
    "            // Le genre de commerce vient d'une table, le lieu de Google.\n"
    "            // On n'affirme ni prix ni stock : seulement ou chercher.\n"
    "            where = ' It is usually a ' + String(sug.kind || 'specialty store')\n"
    "                  + ' item. The closest one I can see is ' + pl.name\n"
    "                  + (pl.address ? (', ' + pl.address) : '')\n"
    "                  + '. I have no prices there, so it stays out of the comparison.';\n"
    "          }\n"
    "        }\n"
    "      } catch (e) { where = ''; }\n"
    "      this._pushChat({ role: 'astride',\n"
    "        text: 'I could not get the shelf for \\u201C' + need + '\\u201D right now. '\n"
    "            + 'That means I have no prices for it, not that it is unavailable.'\n"
    "            + where });\n"
    "      return;\n"
    "    }"
)

EDITS = [("cale vide -> commerce specialise", OLD, NEW, 1)]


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
