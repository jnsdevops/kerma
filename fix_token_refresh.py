"""Renouveler le jeton au lieu de laisser la session mourir au bout d'une heure.

Supabase emet des jetons d'acces valables une heure, accompagnes d'un
refresh_token pour les renouveler. Le frontend jetait ce refresh_token :
il n'enregistrait que l'access_token et l'e-mail.

Jusqu'au 27 decembre ca ne se voyait pas. La verification des jetons
lisait l'algorithme dans l'en-tete non verifie et desactivait la
signature pour ES256 - ce qui desactivait aussi le controle de
l'expiration. Un jeton de la semaine precedente passait encore. C'etait
la faille, pas une fonctionnalite.

L'expiration est desormais verifiee pour de bon. Sans renouvellement, la
session dure une heure puis il faut se reconnecter a la main. Inacceptable
pour une distribution a des familles.

Trois changements :
  - la connexion enregistre le refresh_token ;
  - getToken renouvelle deux minutes avant l'echeance, plutot que
    d'attendre le premier refus ;
  - un seul renouvellement a la fois, meme si plusieurs appels partent
    ensemble.

Les sessions deja ouvertes n'ont pas de refresh_token : il faudra une
derniere reconnexion manuelle, une seule.
"""
import json
import sys

PATH = "index.html"

OLD_LOGIN = """if (data.access_token) {
        const payload = JSON.stringify({ access_token:data.access_token, email });"""

NEW_LOGIN = """if (data.access_token) {
        // Le refresh_token etait jete ici. Sans lui la session meurt au
        // bout d'une heure et le foyer doit se reconnecter a la main.
        const payload = JSON.stringify({ access_token:data.access_token,
          refresh_token:data.refresh_token || '', email });"""

OLD_GET = """  getToken = async () => {
    if (this._jwt) return this._jwt;
    try {
      const raw = sessionStorage.getItem('kerma_session') || localStorage.getItem('kerma_session');
      if (raw) { const sess = JSON.parse(raw); this._jwt = sess.access_token; return this._jwt; }
    } catch(e) {}
    return null;
  };"""

NEW_GET = """  getToken = async () => {
    try {
      const raw = sessionStorage.getItem('kerma_session') || localStorage.getItem('kerma_session');
      if (!raw) return this._jwt || null;
      const sess = JSON.parse(raw) || {};
      const exp = this._expOf(sess.access_token);
      // Deux minutes d'avance : on renouvelle avant l'echeance plutot que
      // d'attendre un refus, qui se presenterait au foyer comme une panne.
      if (sess.refresh_token && (!exp || (Date.now() / 1000) > exp - 120)) {
        const fresh = await this._refresh(sess.refresh_token, sess.email);
        if (fresh) return fresh;
      }
      this._jwt = sess.access_token || null;
      return this._jwt;
    } catch(e) {}
    return this._jwt || null;
  };
  // Ecrit la session la ou elle vit deja : toujours dans sessionStorage,
  // et dans localStorage seulement si « se souvenir de moi » l'y avait mise.
  _saveSession = (obj) => {
    try {
      const payload = JSON.stringify(obj);
      sessionStorage.setItem('kerma_session', payload);
      if (localStorage.getItem('kerma_session')) {
        localStorage.setItem('kerma_session', payload);
      }
    } catch(e) {}
  };
  // Un seul renouvellement a la fois : au reveil de l'application
  // plusieurs appels partent ensemble, et chacun verrait le meme jeton
  // expire. Le premier fait le travail, les autres attendent sa promesse.
  _refresh = async (rt, email) => {
    if (this._refreshing) return this._refreshing;
    this._refreshing = (async () => {
      try {
        const r = await fetch(this._SB_URL + '/auth/v1/token?grant_type=refresh_token', {
          method: 'POST',
          headers: { 'apikey': this._SB_KEY, 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: rt })
        });
        const d = await r.json().catch(() => null);
        if (!d || !d.access_token) return null;
        this._saveSession({ access_token: d.access_token,
          refresh_token: d.refresh_token || rt, email: email || '' });
        this._jwt = d.access_token;
        return this._jwt;
      } catch(e) { return null; }
    })();
    const out = await this._refreshing;
    this._refreshing = null;
    return out;
  };"""

OLD_SUB = """  _subOf = (token) => {
    try {
      const p = String(token || '').split('.')[1];
      if (!p) return '';
      const b = p.replace(/-/g, '+').replace(/_/g, '/');
      const padded = b + '==='.slice((b.length + 3) % 4);
      return (JSON.parse(atob(padded)) || {}).sub || '';
    } catch(e) { return ''; }
  };"""

NEW_SUB = """  _claims = (token) => {
    try {
      const p = String(token || '').split('.')[1];
      if (!p) return null;
      const b = p.replace(/-/g, '+').replace(/_/g, '/');
      return JSON.parse(atob(b + '==='.slice((b.length + 3) % 4))) || null;
    } catch(e) { return null; }
  };
  _subOf = (token) => (this._claims(token) || {}).sub || '';
  _expOf = (token) => {
    const e = (this._claims(token) || {}).exp;
    return typeof e === 'number' ? e : 0;
  };"""


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = (("bloc connexion", OLD_LOGIN, NEW_LOGIN),
             ("getToken", OLD_GET, NEW_GET),
             ("_subOf", OLD_SUB, NEW_SUB))
    for name, old, _ in pairs:
        n = doc.count(old)
        if n != 1:
            print(f"RIEN MODIFIE : {name} trouve {n} fois, attendu 1")
            return 1

    for _, old, new in pairs:
        doc = doc.replace(old, new)

    tail = lines[idx].strip()[end:]
    lines[idx] = json.dumps(doc).replace("/", "\\/") + tail
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  renouvellement du jeton en place")
    return 0


if __name__ == "__main__":
    sys.exit(main())
