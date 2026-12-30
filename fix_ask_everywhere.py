"""La question du format ne doit pas dependre de la porte d'entree.

La galerie - photos, prix, formats - n'etait branchee que sur le chemin
du chat. Neuf endroits construisent un article dans ce fichier ; un seul
declenchait la question.

Concretement : taper « carrots » passe par Astride, donc etait couvert.
Mais racheter depuis le stock, ajouter un besoin tel quel, ou valider des
articles reperes sur une photo ne demandaient rien - Kerma choisissait
seul, avec exactement la logique qui a produit $107.94 d'ail ce matin.

C'est la moitie des facons d'ajouter un article, et probablement la
moitie la plus utilisee au quotidien : le chat sert pour un plat, le
reste pour « il manque du lait ».

Le serveur decide toujours s'il faut demander - rayon ou le format varie,
forme pas encore retenue, quatre au plus. Ces trois portes ne font que
poser la question ; elles ne la creent pas.
"""
import json
import sys

PATH = "index.html"

# ── 1. Un besoin ajoute tel quel ─────────────────────────────────────
OLD_VERBATIM = """  _addVerbatim = (v) => {
    this.setState(s => ({
      items: this._mergeItems([...s.items, this.build(v, 1, true)]),
      justAdded: [v, ...(s.justAdded||[]).filter(x => x.toLowerCase() !== v.toLowerCase())].slice(0, 5),
    }), () => { this.checkAvailability(); this._queueSave(); });
  };"""
NEW_VERBATIM = """  _addVerbatim = (v) => {
    this.setState(s => ({
      items: this._mergeItems([...s.items, this.build(v, 1, true)]),
      justAdded: [v, ...(s.justAdded||[]).filter(x => x.toLowerCase() !== v.toLowerCase())].slice(0, 5),
    }), () => {
      this.checkAvailability(); this._queueSave();
      this._queueShapeAsks([v]);
    });
  };"""

# ── 2. Racheter depuis le stock ──────────────────────────────────────
OLD_REBUY = """    this.setState(s => ({ items:[...s.items, item] }), () => { this.checkAvailability(); this._queueSave(); });
  }"""
NEW_REBUY = """    this.setState(s => ({ items:[...s.items, item] }), () => {
      this.checkAvailability(); this._queueSave();
      // Un rachat porte deja une photo venue de l'historique, mais pas
      // forcement le bon format : c'est ce qu'on avait pris, pas ce
      // qu'on voulait.
      this._queueShapeAsks([name]);
    });
  }"""

# ── 3. Les articles reperes sur une photo ou un texte colle ──────────
OLD_DETECTED = """  addDetected = () => {
    const picks = this.state.detected.filter(d=>d.sel).map(d => this.build(d.name, d.qty, true));
    this.setState(s => ({ items:this._mergeItems([...s.items, ...picks]), flow:null, detected:[], scanState:'idle', menuState:'idle', menuText:'' }), () => { this.checkAvailability(); this._queueSave(); });
  };"""
NEW_DETECTED = """  addDetected = () => {
    const picks = this.state.detected.filter(d=>d.sel).map(d => this.build(d.name, d.qty, true));
    this.setState(s => ({ items:this._mergeItems([...s.items, ...picks]), flow:null, detected:[], scanState:'idle', menuState:'idle', menuText:'' }), () => {
      this.checkAvailability(); this._queueSave();
      this._queueShapeAsks(picks.map(p => p.name));
    });
  };"""

# ── 4. Ne pas poser la question par-dessus une autre ─────────────────
# Trois portes peuvent maintenant ouvrir une file. Si le foyer ajoute du
# lait pendant qu'une galerie attend sa reponse, la seconde ecraserait la
# premiere et la question en cours disparaitrait sans reponse.
OLD_QUEUE = """      const q = (d && d.needs) || [];
      if (!q.length) return;
      this.setState({ shapeQueue: q, shapeMore: (d && d.more) || 0 },
                    () => this._nextShapeAsk());"""
NEW_QUEUE = """      const q = (d && d.needs) || [];
      if (!q.length) return;
      // Une galerie attend deja une reponse : on met a la suite plutot
      // que d'ecraser. Sinon la question en cours disparaitrait de
      // l'ecran sans que personne y ait repondu.
      const _busy = (this.state.shapeQueue || []).length > 0;
      const _merged = _busy
        ? (this.state.shapeQueue || []).concat(
            q.filter(n => (this.state.shapeQueue || []).indexOf(n) < 0))
        : q;
      this.setState({ shapeQueue: _merged,
                      shapeMore: (d && d.more) || 0 },
                    () => { if (!_busy) this._nextShapeAsk(); });"""


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = [
        ("besoin tel quel", OLD_VERBATIM, NEW_VERBATIM, 1),
        ("rachat depuis le stock", OLD_REBUY, NEW_REBUY, 1),
        ("articles reperes", OLD_DETECTED, NEW_DETECTED, 1),
        ("file d'attente", OLD_QUEUE, NEW_QUEUE, 1),
    ]

    for name, old, _, want in pairs:
        n = doc.count(old)
        if n != want:
            print(f"RIEN MODIFIE : {name} trouve {n} fois, attendu {want}")
            return 1

    for _, old, new, _ in pairs:
        doc = doc.replace(old, new, 1)

    lines[idx] = json.dumps(doc).replace("/", "\\/") + lines[idx].strip()[end:]
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  la question ne depend plus de la porte d'entree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
