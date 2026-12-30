"""Kerma pose la question lui-meme, au lieu d'attendre qu'on la demande.

La galerie de produits existe depuis le 22 decembre - photos, prix,
formats, le foyer tranche. Elle ne s'ouvrait que si le foyer tapait
« montre-moi les options ». Jamais quand c'etait KERMA qui doutait.

Or il doute souvent, et il ne le disait pas : « 3 carrots » achetait
trois sacs de deux livres, « 2 lb chicken » deux barquettes. Le format
depend de ce que l'enseigne met dans un sachet, et nous l'ignorons.

Apres un ajout, Kerma demande donc au serveur sur quels besoins il doit
faire choisir, puis enchaine les galeries une par une. Le serveur en
rend quatre au plus, saute ce qui est deja retenu, et ne retient que les
rayons ou le format varie vraiment.

Ce qui reste est annonce (« 3 more after this ») plutot que tu : une
file invisible est une file qui inquiete.

Et « Skip these » existe a chaque etape. Une question a laquelle on ne
peut pas echapper n'est pas une question, c'est un peage.
"""
import json
import sys

PATH = "index.html"

# ── 1. Apres un ajout, demander ce qui doit etre tranche ─────────────
OLD_ACCEPT = """    }, () => { this.checkAvailability(); this._queueSave(); this._saveChat(); });
  };
  askAstride = async (text) => {"""
NEW_ACCEPT = """    }, () => {
      this.checkAvailability(); this._queueSave(); this._saveChat();
      this._queueShapeAsks(m.proposed.map(r => r.name));
    });
  };
  // Sur lesquels de ces besoins Kerma ne sait pas quel format acheter ?
  // Appele APRES l'ajout : les articles apparaissent tout de suite, la
  // question vient une seconde plus tard. Faire attendre la liste pour
  // resoudre des rayons rendrait chaque ajout poussif.
  _queueShapeAsks = async (names) => {
    try {
      const token = await this.getToken(); if (!token) return;
      const r = await this._fetchT(this._RAILWAY + '/v1/shape/needed', {
        method: 'POST',
        headers: { 'Content-Type':'application/json',
                   'Authorization':'Bearer ' + token },
        body: JSON.stringify({ items: (names || []).filter(Boolean) }) });
      if (!r.ok) return;
      const d = await r.json();
      const q = (d && d.needs) || [];
      if (!q.length) return;
      this.setState({ shapeQueue: q, shapeMore: (d && d.more) || 0 },
                    () => this._nextShapeAsk());
    } catch (e) { /* ne pas demander vaut mieux que bloquer une liste */ }
  };
  // Une galerie a la fois. Les enchainer toutes d'un coup donnerait un
  // mur de produits au lieu d'une question.
  _nextShapeAsk = () => {
    const q = (this.state.shapeQueue || []).slice();
    const need = q.shift();
    this.setState({ shapeQueue: q });
    if (need) this.optionsInChat(need);
  };
  // Le foyer abandonne la file. Kerma choisira seul et le dira.
  skipShapeAsks = () => {
    this.setState({ shapeQueue: [], shapeMore: 0 }, () => {
      this._pushChat({ role: 'astride',
        text: 'Fine \\u2014 I will pick a size myself and show you what I '
            + 'chose with the prices. You can change any of them there.' });
    });
  };
  askAstride = async (text) => {"""

# ── 2. Apres un choix, passer au suivant ─────────────────────────────
OLD_LEARN = """      // Retenir la FORME, pour ne plus jamais reposer la question.
      this._learnShape(need, p);"""
NEW_LEARN = """      // Retenir la FORME, pour ne plus jamais reposer la question.
      this._learnShape(need, p);
      // Puis le besoin suivant de la file, s'il en reste un.
      if ((this.state.shapeQueue || []).length) this._nextShapeAsk();"""

# ── 3. Dire ce qui reste, et offrir d'en sortir ──────────────────────
OLD_PUSH = """    this._pushChat({ role: 'astride', optionFor: need, options: rows,
      text: usual
        ? ('Here is what is on the shelf for ' + need
           + '. You usually buy ' + usual + '. Nothing is chosen yet.')
        : ('Here is what is on the shelf for ' + need + '. Nothing is chosen yet.') });"""
NEW_PUSH = """    // Ce qui reste a trancher, dit plutot que tu : une file invisible
    // est une file qui inquiete. Le compte inclut ce que le serveur a
    // garde pour la prochaine liste.
    const _left = (this.state.shapeQueue || []).length
                + (Number(this.state.shapeMore) || 0);
    const _tail = _left
      ? (' ' + _left + ' more after this \\u2014 then I will remember.')
      : '';
    this._pushChat({ role: 'astride', optionFor: need, options: rows,
      // Une question a laquelle on ne peut pas echapper est un peage.
      canSkip: _left > 0,
      text: usual
        ? ('Here is what is on the shelf for ' + need
           + '. You usually buy ' + usual + '. Nothing is chosen yet.' + _tail)
        : ('Here is what is on the shelf for ' + need
           + '. Nothing is chosen yet.' + _tail) });"""

# ── 4. L'etat et le rendu du bouton ──────────────────────────────────
OLD_STATE = """    // {besoin: {form, size, brand, example}} - ce que le foyer a
    // choisi, sans prix ni enseigne.
    shapes: {},"""
NEW_STATE = """    // {besoin: {form, size, brand, example}} - ce que le foyer a
    // choisi, sans prix ni enseigne.
    shapes: {},
    // Les besoins dont Kerma ignore le format, un par un.
    shapeQueue: [], shapeMore: 0,"""

OLD_VM = "        hasLinks: !!(m.links && "
NEW_VM = ("        canSkip: !!m.canSkip && !!(m.options && m.options.length),\n"
          "        skipAsks: () => this.skipShapeAsks(),\n"
          "        hasLinks: !!(m.links && ")


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = [
        ("apres un ajout", OLD_ACCEPT, NEW_ACCEPT, 1),
        ("apres un choix", OLD_LEARN, NEW_LEARN, 1),
        ("texte de la galerie", OLD_PUSH, NEW_PUSH, 1),
        ("etat", OLD_STATE, NEW_STATE, 1),
        ("modele de vue", OLD_VM, NEW_VM, 1),
    ]

    for name, old, _, want in pairs:
        n = doc.count(old)
        if n != want:
            print(f"RIEN MODIFIE : {name} trouve {n} fois, attendu {want}")
            return 1

    for _, old, new, _ in pairs:
        doc = doc.replace(old, new)

    lines[idx] = json.dumps(doc).replace("/", "\\/") + lines[idx].strip()[end:]
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  Kerma demande de lui-meme, une question a la fois")
    return 0


if __name__ == "__main__":
    sys.exit(main())
