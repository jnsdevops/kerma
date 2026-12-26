#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Un nom choisi, pas un fragment d'adresse e-mail.

« Good evening, Sonsangjano ». Personne n'a jamais choisi ce mot : il
vient du prefixe de l'adresse, et le code l'admettait - « Le nom affiche
vient de l'adresse e-mail, faute de mieux ».

Le foyer peut desormais poser le sien, depuis Preferences, a cote du
vehicule et de la position. Il voyage avec les autres reglages du
compte, donc il suit l'utilisateur d'un appareil a l'autre.

Le nom tire de l'adresse reste le repli : il vaut mieux qu'un ecran
vide, et il disparait des qu'un vrai nom est pose.
"""
import json
import sys

PATH = "index.html"

OLD_FN = (
    "  _displayName(){\n"
    "    const sess = this.state.session;\n"
    "    const email = (sess && sess.email) || '';\n"
    "    const local = email.split('@')[0] || '';\n"
    "    const nm = local.split(/[._-]/)\n"
    "      .map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ').trim();\n"
    "    return /[A-Za-z]{3}/.test(nm) ? nm : '';\n"
    "  }"
)
NEW_FN = (
    "  _displayName(){\n"
    "    // Le nom que le foyer a choisi passe avant tout le reste.\n"
    "    const own = String(this.state.displayName || '').trim();\n"
    "    if (own) { return own.slice(0, 40); }\n"
    "    // A defaut seulement, le prefixe de l'adresse - qui donnait\n"
    "    // « Sonsangjano ». Mieux qu'un ecran vide, et rien de plus.\n"
    "    const sess = this.state.session;\n"
    "    const email = (sess && sess.email) || '';\n"
    "    const local = email.split('@')[0] || '';\n"
    "    const nm = local.split(/[._-]/)\n"
    "      .map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ').trim();\n"
    "    return /[A-Za-z]{3}/.test(nm) ? nm : '';\n"
    "  }\n"
    "  // Demande son nom au foyer. Une invite suffit : c'est une ligne de\n"
    "  // texte, pas un ecran. Vide, on revient au prefixe de l'adresse.\n"
    "  editName = () => {\n"
    "    const cur = String(this.state.displayName || '');\n"
    "    const v = window.prompt('What should I call you?', cur);\n"
    "    if (v === null) { return; }\n"
    "    this.setState({ displayName: String(v).trim().slice(0, 40) },\n"
    "                  this.saveProfile);\n"
    "  };"
)

OLD_SAVE = (
    "    const prefs = { onboarded:true, household:s.household, members:this._hhComp(),\n"
    "                    vehicle:s.vehicle,\n"
    "                    priority:s.priority, timeValue:s.timeValue,\n"
    "                    allergies:_lim.allergies, diet:_lim.diet };"
)
NEW_SAVE = (
    "    const prefs = { onboarded:true, household:s.household, members:this._hhComp(),\n"
    "                    vehicle:s.vehicle,\n"
    "                    priority:s.priority, timeValue:s.timeValue,\n"
    "                    // Le nom appartient au compte, pas au navigateur :\n"
    "                    // il suit le foyer d'un appareil a l'autre.\n"
    "                    display_name: String(s.displayName || '').slice(0, 40),\n"
    "                    allergies:_lim.allergies, diet:_lim.diet };"
)

OLD_LOAD = "      if (pr.vehicle) next.vehicle = pr.vehicle;"
NEW_LOAD = (
    "      if (pr.vehicle) next.vehicle = pr.vehicle;\n"
    "      if (typeof pr.display_name === 'string') {\n"
    "        next.displayName = pr.display_name.slice(0, 40);\n"
    "      }"
)

OLD_ROW = (
    "        {icon:'\U0001F697',tint:'#EAF2F8',label:'Vehicle',value: VEHICLE_LABELS[s.vehicle] || 'Not set',\n"
    "         tap: ()=>this.editSetting(1)},"
)
NEW_ROW = (
    "        {icon:'\u270F\uFE0F',tint:'#EAF2F8',label:'Name',\n"
    "         value: String(s.displayName || '').trim() || 'From your email',\n"
    "         tap: this.editName},\n"
    "        {icon:'\U0001F697',tint:'#EAF2F8',label:'Vehicle',value: VEHICLE_LABELS[s.vehicle] || 'Not set',\n"
    "         tap: ()=>this.editSetting(1)},"
)

EDITS = [("nom choisi avant l'adresse", OLD_FN, NEW_FN, 1),
         ("enregistrement du nom", OLD_SAVE, NEW_SAVE, 1),
         ("relecture du nom", OLD_LOAD, NEW_LOAD, 1),
         ("ligne Name dans Preferences", OLD_ROW, NEW_ROW, 1)]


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
