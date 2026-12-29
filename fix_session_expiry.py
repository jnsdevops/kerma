"""Une session morte doit se renouveler, ou le dire. Jamais se taire.

Journal du 29 decembre, 13h33 : auth.expired sur /v1/lists/active,
/v1/stock/predict, /v1/ask, /v1/ask/stream. Que des 401, en rafale.
L'application, elle, n'affichait rien - ni message, ni retour a la
connexion. Le foyer voit une application qui ne repond plus et ne sait
pas pourquoi.

Supabase emet des jetons d'une heure. Le renouvellement ajoute le 27
decembre fonctionne, mais seulement pour une session ouverte APRES
lui : les plus anciennes n'ont pas de refresh_token, et rien ne le
remarquait.

Deux manques, un seul endroit pour les combler - _fetchT, par ou passent
les quarante appels de l'application.

  - Un 401 declenche un renouvellement et rejoue la requete. Ce qui
    etait une panne devient invisible, ce qui est le bon comportement :
    personne ne devrait remarquer qu'un jeton a une duree de vie.

  - Si le renouvellement est impossible - pas de refresh_token, ou refus
    de Supabase - la session est morte. On l'efface et on ramene a la
    connexion avec la raison. Mieux vaut redemander un mot de passe
    qu'afficher une application inerte.
"""
import json
import sys

PATH = "index.html"

OLD = """  _fetchT = (url, opts) => {
    const slow = /receipt\\/scan|receipt\\/reconcile|dish\\/ingredients|optimize|products\\//.test(url);
    // Le chat a son propre budget. L'hebergement en offre gratuite
    // s'endort, et un reveil prend 30 a 60 s AVANT que le modele ne
    // commence a repondre. A 45 s l'app abandonnait d'elle-meme puis
    // accusait le serveur.
    const chat = /v1\\/ask/.test(url);
    const c = new AbortController();
    // L'optimisation subit le meme reveil que le chat, et travaille
    // davantage une fois reveillee : elle merite le meme budget.
    const heavy = chat || /v1\\/optimize/.test(url);
    const t = setTimeout(() => c.abort(), heavy ? 90000 : (slow ? 45000 : 15000));
    return fetch(url, Object.assign({}, opts, { signal: c.signal }))
      .finally(() => clearTimeout(t));
  };"""

NEW = """  _fetchT = async (url, opts) => {
    const slow = /receipt\\/scan|receipt\\/reconcile|dish\\/ingredients|optimize|products\\//.test(url);
    // Le chat a son propre budget. L'hebergement en offre gratuite
    // s'endort, et un reveil prend 30 a 60 s AVANT que le modele ne
    // commence a repondre. A 45 s l'app abandonnait d'elle-meme puis
    // accusait le serveur.
    const chat = /v1\\/ask/.test(url);
    // L'optimisation subit le meme reveil que le chat, et travaille
    // davantage une fois reveillee : elle merite le meme budget.
    const heavy = chat || /v1\\/optimize/.test(url);
    const budget = heavy ? 90000 : (slow ? 45000 : 15000);

    const run = (o) => {
      const c = new AbortController();
      const t = setTimeout(() => c.abort(), budget);
      return fetch(url, Object.assign({}, o, { signal: c.signal }))
        .finally(() => clearTimeout(t));
    };

    const resp = await run(opts);

    // Un jeton Supabase vit une heure. Sans ce qui suit, l'application
    // enchainait les 401 en silence : ni message, ni retour a la
    // connexion, juste une application qui cesse de repondre.
    if (resp.status !== 401 || String(url).indexOf(this._RAILWAY) !== 0) {
      return resp;
    }
    const fresh = await this._reauth();
    if (!fresh) { this._sessionDead(); return resp; }
    const o2 = Object.assign({}, opts || {});
    o2.headers = Object.assign({}, (opts && opts.headers) || {},
                               { 'Authorization': 'Bearer ' + fresh });
    return run(o2);
  };
  // Une seule tentative, et seulement si on a de quoi la faire.
  _reauth = async () => {
    try {
      const raw = sessionStorage.getItem('kerma_session') || localStorage.getItem('kerma_session');
      const sess = raw ? (JSON.parse(raw) || {}) : {};
      if (!sess.refresh_token) return null;
      this._jwt = null;
      return await this._refresh(sess.refresh_token, sess.email);
    } catch(e) { return null; }
  };
  // Plus rien ne peut sauver cette session. Le dire et redemander le mot
  // de passe vaut mieux qu'une application inerte dont personne ne
  // comprend le silence.
  _sessionDead = () => {
    if (this.state.session === false) return;
    this.logout();
    this.setState({ authError: 'Your session expired. Please sign in again.' });
  };"""


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    n = doc.count(OLD)
    if n != 1:
        print(f"RIEN MODIFIE : _fetchT trouve {n} fois, attendu 1")
        return 1

    doc = doc.replace(OLD, NEW)
    lines[idx] = json.dumps(doc).replace("/", "\\/") + lines[idx].strip()[end:]
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  401 : renouveler puis rejouer, sinon ramener a la connexion")
    return 0


if __name__ == "__main__":
    sys.exit(main())
