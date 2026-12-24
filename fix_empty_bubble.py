#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Supprimer la bulle vide qui doublait le message de la cale.

Capture du 24/12 : deux bulles l'une sous l'autre, « Here is what is on
the shelf - you pick. » puis « Here is what is on the shelf for vinegar.
Nothing is chosen yet. »

Le backend injectait une phrase de repli quand le modele n'avait rien
dit, et l'ecran ecrivait ensuite la sienne - meilleure, puisqu'elle
nomme le besoin et la marque habituelle du foyer. La phrase du backend
est supprimee ; il reste a ne pas pousser une bulle vide a sa place.
"""
import json
import sys

PATH = "index.html"

OLD = (
    "const said = d.reply || d.question || '';\n"
    "    this._pushChat({ role: 'astride', text: said,"
)
NEW = (
    "const said = d.reply || d.question || '';\n"
    "    // Ce qui suit ecrit son propre message : la cale nomme le besoin,\n"
    "    // le plan montre ses scenarios. Quand Astride n'a rien dit et que\n"
    "    // la bulle ne porterait rien d'autre, on ne la pousse pas - c'est\n"
    "    // ce qui faisait dire deux fois la meme chose.\n"
    "    const _then = () => {\n"
    "      if (d.intent === 'plan') this.planInChat();\n"
    "      else if (d.intent === 'options' && d.option_for) {\n"
    "        this.optionsInChat(d.option_for);\n"
    "      }\n"
    "    };\n"
    "    const _carries = !!(rows.length\n"
    "      || (d.proposed_changes && d.proposed_changes.length)\n"
    "      || (d.links && d.links.length) || d.fail);\n"
    "    if (!String(said).trim() && !_carries) { _then(); return; }\n"
    "    this._pushChat({ role: 'astride', text: said,"
)

OLD_CB = (
    "                     kind: d.intent || '' },\n"
    "      () => {\n"
    "        if (d.intent === 'plan') this.planInChat();\n"
    "        else if (d.intent === 'options' && d.option_for) {\n"
    "          this.optionsInChat(d.option_for);\n"
    "        }\n"
    "      });"
)
NEW_CB = (
    "                     kind: d.intent || '' },\n"
    "      _then);"
)

EDITS = [("garde de la bulle vide", OLD, NEW, 1),
         ("rappel unifie", OLD_CB, NEW_CB, 1)]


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
