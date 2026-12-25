#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rendre modifiables les reglages qui pesent le plus sur le plan.

Profil, sections Preferences et Shopping. Cinq lignes avec un chevron,
dont trois ne font rien :

    Vehicle        tap:()=>{}        un gestionnaire vide
    People         tap:this.goPeople fonctionne
    Location       aucun tap
    Optimize for   aucun tap
    Keep out       tap:editLimits    fonctionne

Les trois mortes sont precisement celles qui changent le plus le
resultat : le vehicule decide du cout carburant, la position decide de
toutes les distances - et donc de la recherche d'un commerce
specialise - et « Optimize for » decide de l'arbitrage entier entre
prix, temps et qualite.

Aucun ecran n'est dessine ici. Le foyer a deja repondu a ces questions a
l'inscription, et editLimits montrait la voie : rouvrir l'ecran
d'inscription a la bonne question, « une seule implementation ».

Une difficulte reelle : editLimits fonctionnait parce que les
contraintes sont la DERNIERE question - y repondre terminait le
parcours. Rouvrir le vehicule, qui est la deuxieme, aurait enchaine sur
la priorite puis sur les contraintes. D'ou obSingle : on rouvre une
question, une seule, et on referme.
"""
import json
import sys

PATH = "index.html"

OLD_PICK = (
    "  obPick(key, val){\n"
    "    this.setState(s=>{\n"
    "      const n = { [key]: val };\n"
    "      if (s.obStep < this._obLast()) { n.obStep = s.obStep + 1; }\n"
    "      else { n.onboarded = true; }\n"
    "      return n;\n"
    "    }, () => { if (this.state.onboarded) this.saveProfile(); });\n"
    "  }"
)
NEW_PICK = (
    "  obPick(key, val){\n"
    "    this.setState(s=>{\n"
    "      const n = { [key]: val };\n"
    "      // obSingle : le foyer est venu changer UNE chose depuis son\n"
    "      // profil, pas refaire son inscription. On referme apres sa\n"
    "      // reponse au lieu d'enchainer sur les questions suivantes.\n"
    "      if (!s.obSingle && s.obStep < this._obLast()) { n.obStep = s.obStep + 1; }\n"
    "      else { n.onboarded = true; n.obSingle = false; }\n"
    "      return n;\n"
    "    }, () => { if (this.state.onboarded) this.saveProfile(); });\n"
    "  }"
)

OLD_DONE = (
    "  obDone(){\n"
    "    this.setState(s=>(s.obStep < this._obLast()\n"
    "      ? { obStep:s.obStep+1 } : { onboarded:true }),\n"
    "      () => { if (this.state.onboarded) this.saveProfile(); });\n"
    "  }"
)
NEW_DONE = (
    "  obDone(){\n"
    "    this.setState(s=>((!s.obSingle && s.obStep < this._obLast())\n"
    "      ? { obStep:s.obStep+1 } : { onboarded:true, obSingle:false }),\n"
    "      () => { if (this.state.onboarded) this.saveProfile(); });\n"
    "  }"
)

OLD_SKIP = "  obSkip(){ this.setState({ onboarded:true }, () => this.saveProfile()); }"
NEW_SKIP = "  obSkip(){ this.setState({ onboarded:true, obSingle:false }, () => this.saveProfile()); }"

OLD_EDIT = (
    "  editLimits(){ this.setState({ onboarded:false, obStep:this._obLast() }); }"
)
NEW_EDIT = (
    "  // Rouvre UNE question de l'inscription : meme ecran, memes choix,\n"
    "  // une seule implementation. Les index suivent l'ordre du tableau OB :\n"
    "  // 0 foyer, 1 vehicule, 2 priorite, 3 contraintes.\n"
    "  editSetting(step){ this.setState({ onboarded:false, obStep:step, obSingle:true }); }\n"
    "  editLimits(){ this.editSetting(this._obLast()); }\n"
    "  // La position n'est pas une question d'inscription : c'est une\n"
    "  // permission du navigateur. On la demande, et on dit franchement\n"
    "  // quand elle est refusee - sans elle Kerma ne mesure aucune\n"
    "  // distance reelle et ne trouve aucun commerce specialise.\n"
    "  useMyLocation = async () => {\n"
    "    const g = await this.getGeolocation();\n"
    "    if (!g) {\n"
    "      window.alert('I could not read your location. Allow it for Kerma in '\n"
    "        + 'your browser settings, then tap Location again. Without it I '\n"
    "        + 'cannot measure real distances.');\n"
    "      return;\n"
    "    }\n"
    "    this.setState({ geoTick: (this.state.geoTick || 0) + 1 });\n"
    "  };"
)

OLD_ROWS = (
    "        {icon:'\U0001F697',tint:'#EAF2F8',label:'Vehicle',value: VEHICLE_LABELS[s.vehicle] || 'Not set',tap:()=>{}},"
)
NEW_ROWS = (
    "        {icon:'\U0001F697',tint:'#EAF2F8',label:'Vehicle',value: VEHICLE_LABELS[s.vehicle] || 'Not set',\n"
    "         tap: ()=>this.editSetting(1)},"
)

OLD_LOC = (
    "        {icon:'\U0001F4CD',tint:'#FCE9E6',label:'Location',value: ((s.hhData && s.hhData.households && s.hhData.households.city) || (this._geo ? 'Located' : '')) || 'Not set'} ]},"
)
NEW_LOC = (
    "        {icon:'\U0001F4CD',tint:'#FCE9E6',label:'Location',value: ((s.hhData && s.hhData.households && s.hhData.households.city) || (this._geo ? 'Located' : '')) || 'Not set',\n"
    "         tap: this.useMyLocation} ]},"
)

OLD_PRIO = (
    "        {icon:'\u2696\ufe0f',tint:'#F1EBF6',label:'Optimize for',value: PRIORITY_LABELS[s.priority] || 'Not set'},"
)
NEW_PRIO = (
    "        {icon:'\u2696\ufe0f',tint:'#F1EBF6',label:'Optimize for',value: PRIORITY_LABELS[s.priority] || 'Not set',\n"
    "         tap: ()=>this.editSetting(2)},"
)

EDITS = [
    ("mode une seule question (obPick)", OLD_PICK, NEW_PICK, 1),
    ("mode une seule question (obDone)", OLD_DONE, NEW_DONE, 1),
    ("obSkip remet le drapeau a zero", OLD_SKIP, NEW_SKIP, 1),
    ("editSetting et useMyLocation", OLD_EDIT, NEW_EDIT, 1),
    ("ligne Vehicle", OLD_ROWS, NEW_ROWS, 1),
    ("ligne Location", OLD_LOC, NEW_LOC, 1),
    ("ligne Optimize for", OLD_PRIO, NEW_PRIO, 1),
]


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
