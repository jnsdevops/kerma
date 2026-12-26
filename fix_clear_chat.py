#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Effacer la conversation avec Astride.

Le fil s'accumulait sans fin - soixante messages gardes, renvoyes a
chaque requete comme contexte. Aucun moyen de repartir de zero, alors
qu'une conversation encombree coute deux fois : elle egare Astride, qui
raisonne sur des echanges perimes, et elle allonge chaque appel.

Le fil vit uniquement sur l'appareil, dans localStorage, et voyage dans
le corps de chaque requete. L'effacer localement l'efface donc
reellement : rien a nettoyer cote serveur.

Un bouton dans l'en-tete qui existe deja, a cote du retour. Il demande
confirmation : une conversation effacee ne revient pas.
"""
import json
import sys

PATH = "index.html"

OLD_HEAD = (
    '            <div style="flex:1;min-width:0">\n'
    '              <div style="font-size:16.5px;font-weight:700;color:#fff;letter-spacing:-.3px">Astride</div>\n'
    '              <div style="font-size:11.5px;font-weight:500;color:#7FA394">She proposes. You decide.</div>\n'
    '            </div>\n'
    '          </div>'
)
NEW_HEAD = (
    '            <div style="flex:1;min-width:0">\n'
    '              <div style="font-size:16.5px;font-weight:700;color:#fff;letter-spacing:-.3px">Astride</div>\n'
    '              <div style="font-size:11.5px;font-weight:500;color:#7FA394">She proposes. You decide.</div>\n'
    '            </div>\n'
    '            <button onclick="{{ clearChat }}" style="height:34px;padding:0 13px;border-radius:11px;background:rgba(255,255,255,.08);color:#9FBCAE;font-size:12.5px;font-weight:600;flex:none">Clear</button>\n'
    '          </div>'
)

OLD_FN = (
    "  setChatInput = (e) => this.setState({ chatInput: e.target.value });"
)
NEW_FN = (
    "  // Repartir de zero. Le fil ne vit que sur cet appareil et voyage\n"
    "  // dans chaque requete : l'effacer ici l'efface pour de bon, et\n"
    "  // allege du meme coup les appels suivants. On demande, parce qu'une\n"
    "  // conversation effacee ne revient pas.\n"
    "  clearChat = () => {\n"
    "    if (!(this.state.chat || []).length) { return; }\n"
    "    if (!window.confirm('Clear this conversation? Your list and pantry stay as they are.')) { return; }\n"
    "    this.setState({ chat: [], chatInput: '' }, () => {\n"
    "      try { localStorage.removeItem(this._CHAT_KEY); } catch (e) {}\n"
    "    });\n"
    "  };\n"
    "  setChatInput = (e) => this.setState({ chatInput: e.target.value });"
)

OLD_VALS = "      dismissNoPlan: () => this.setState({ noPlanReason:'' }),"
NEW_VALS = ("      clearChat: this.clearChat,\n"
            "      dismissNoPlan: () => this.setState({ noPlanReason:'' }),")

EDITS = [("bouton dans l'en-tete", OLD_HEAD, NEW_HEAD, 1),
         ("methode clearChat", OLD_FN, NEW_FN, 1),
         ("valeur de rendu", OLD_VALS, NEW_VALS, 1)]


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
