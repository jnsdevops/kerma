"""Tirer l'identifiant du foyer du jeton, pas d'un champ qui n'existe pas.

A la connexion, la session est enregistree ainsi :

    JSON.stringify({ access_token: data.access_token, email })

Il n'y a pas de champ `user`. Or _uid() et l'initialisation de l'etat
lisent tous deux `JSON.parse(raw).user.id`. _uid() a donc TOUJOURS rendu
une chaine vide, et comme l'ecriture est gardee par `if (u)`, le marqueur
`kerma_onboarded:<uid>` n'a jamais ete ecrit une seule fois. Le filet
local n'a jamais existe : seul un aller-retour reussi vers /v1/profile
pouvait empecher l'onboarding de revenir.

Ca compte parce que Render s'endort. Au reveil, la lecture du profil
echoue ou expire, et l'onboarding se reaffiche - pour cette seule raison,
sans que rien ne soit casse.

On derive donc l'identifiant du claim `sub` du jeton, toujours present.
Aucune reconnexion necessaire : les sessions deja ouvertes portent deja
leur access_token.
"""
import json
import sys

PATH = "index.html"

OLD_UID = """  _uid = () => {
    try {
      const raw = sessionStorage.getItem('kerma_session') || localStorage.getItem('kerma_session');
      if (raw) return ((JSON.parse(raw).user) || {}).id || '';
    } catch(e) {}
    return '';
  };"""

NEW_UID = """  _uid = () => {
    try {
      const raw = sessionStorage.getItem('kerma_session') || localStorage.getItem('kerma_session');
      if (!raw) return '';
      const sess = JSON.parse(raw) || {};
      if (sess.user && sess.user.id) return sess.user.id;
      return this._subOf(sess.access_token);
    } catch(e) {}
    return '';
  };
  // La session enregistree a la connexion ne contient que access_token et
  // email : il n'y a pas de champ user, donc le lire rendait toujours ''.
  // Le claim sub du jeton porte le meme identifiant et est toujours la.
  _subOf = (token) => {
    try {
      const p = String(token || '').split('.')[1];
      if (!p) return '';
      const b = p.replace(/-/g, '+').replace(/_/g, '/');
      const padded = b + '==='.slice((b.length + 3) % 4);
      return (JSON.parse(atob(padded)) || {}).sub || '';
    } catch(e) { return ''; }
  };"""

OLD_INIT = """onboarded: (() => { try {
      const raw = sessionStorage.getItem('kerma_session') || localStorage.getItem('kerma_session');
      const uid = raw ? ((JSON.parse(raw).user) || {}).id : '';
      return uid ? localStorage.getItem('kerma_onboarded:' + uid) === '1' : false;"""

NEW_INIT = """onboarded: (() => { try {
      const raw = sessionStorage.getItem('kerma_session') || localStorage.getItem('kerma_session');
      const sess = raw ? (JSON.parse(raw) || {}) : {};
      let uid = (sess.user || {}).id || '';
      if (!uid && sess.access_token) {
        const p = String(sess.access_token).split('.')[1] || '';
        const b = p.replace(/-/g, '+').replace(/_/g, '/');
        if (b) uid = (JSON.parse(atob(b + '==='.slice((b.length + 3) % 4))) || {}).sub || '';
      }
      return uid ? localStorage.getItem('kerma_onboarded:' + uid) === '1' : false;"""


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    for name, old in (("_uid", OLD_UID), ("init onboarded", OLD_INIT)):
        n = doc.count(old)
        if n != 1:
            print(f"RIEN MODIFIE : {name} trouve {n} fois, attendu 1")
            return 1

    doc = doc.replace(OLD_UID, NEW_UID).replace(OLD_INIT, NEW_INIT)

    tail = lines[idx].strip()[end:]
    lines[idx] = json.dumps(doc).replace("/", "\\/") + tail
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  _uid derive desormais l'identifiant du claim sub")
    return 0


if __name__ == "__main__":
    sys.exit(main())
