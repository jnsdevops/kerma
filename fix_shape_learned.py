"""Retenir la forme choisie, et cesser d'epingler un magasin sur un besoin.

Choisir un produit dans le fil ecrivait ceci sur l'article :

    {label, brand, price: "$3.98", store: "Kroger", source: "kroger"}

Un prix Kroger et une enseigne Kroger epingles sur un besoin. La
comparaison multi-magasins mourait sur cette ligne. Plus le foyer
choisissait, moins Kerma savait comparer.

Desormais le choix retient la FORME - frais ou conserve, le format, la
marque - qui vaut dans n'importe quel magasin, et le prix de chaque
enseigne continue de venir de l'enseigne.

Et un defaut trouve en chemin, plus grave que celui-la : le corps envoye
a /v1/optimize ne portait `preferences` QUE si le foyer avait declare une
allergie ou un regime. Les niveaux de flexibilite poses a la main -
flexible, preferred, strict - n'ont donc JAMAIS atteint le moteur. Le
reglage existait des deux cotes et le fil entre les deux n'avait jamais
ete tire. Meme classe de panne que l'asyncio et que _priced_only : un
mecanisme juste que rien n'alimente.
"""
import json
import sys

PATH = "index.html"

# ── 1. Le choix retient la forme, pas le magasin ─────────────────────
OLD_PICK = """    const opt = { label: p.brand || p.name,
                  brand: (p.brand ? p.brand + ' \\u00b7 ' : '') + (p.size || ''),
                  price: '$' + Number(p.price || 0).toFixed(2),
                  store: (p.store || p.store_name || 'Kroger'),
                  best: false, image: p.image, source: 'kroger',
                  sourcedAt: Date.now() };"""
NEW_PICK = """    // Ni prix ni enseigne : ce produit a ete vu chez un marchand, mais
    // le besoin doit rester chiffrable partout. Le prix de chaque
    // enseigne vient de l'enseigne, comme pour toutes les autres lignes.
    const opt = { label: p.brand || p.name,
                  brand: (p.brand ? p.brand + ' \\u00b7 ' : '') + (p.size || ''),
                  size: p.size || '', best: false, image: p.image };"""

OLD_AFTER = """      this.checkAvailability(); this._queueSave(); this._saveChat();
      if (this.state.flow === 'decision') this._replanAfterCorrection();
    });
  };"""
NEW_AFTER = """      this.checkAvailability(); this._queueSave(); this._saveChat();
      // Retenir la FORME, pour ne plus jamais reposer la question.
      this._learnShape(need, p);
      if (this.state.flow === 'decision') this._replanAfterCorrection();
    });
  };
  // Ce que le foyer veut comme type de produit pour ce besoin. Le
  // serveur n'en garde que la forme : derive() jette le prix, l'enseigne
  // et le code-barres. Best-effort - un choix non retenu se redemande,
  // il ne casse rien.
  _learnShape = async (need, p) => {
    try {
      const token = await this.getToken(); if (!token) return;
      const r = await this._fetchT(this._RAILWAY + '/v1/shape', {
        method: 'PUT',
        headers: { 'Content-Type':'application/json',
                   'Authorization':'Bearer ' + token },
        body: JSON.stringify({ need: String(need || ''),
                               name: String(p.name || ''),
                               size: String(p.size || ''),
                               brand: String(p.brand || ''),
                               categories: p.categories || [] }) });
      if (!r.ok) return;
      const d = await r.json();
      if (d && d.shapes) this.setState({ shapes: d.shapes });
    } catch (e) { /* une forme non retenue se redemande */ }
  };
  // Les formes deja retenues, lues une fois par session. Sans elles
  // l'ecran reposerait des questions deja tranchees.
  loadShapes = async () => {
    try {
      const token = await this.getToken(); if (!token) return;
      const r = await this._fetchT(this._RAILWAY + '/v1/shape', {
        headers: { 'Authorization':'Bearer ' + token } });
      if (!r.ok) return;
      const d = await r.json();
      if (d && d.shapes) this.setState({ shapes: d.shapes });
    } catch (e) { /* sans memoire on redemande, on ne casse pas */ }
  };"""

# ── 2. Une option sans prix ne doit pas produire "$NaN" ──────────────
OLD_RANGE = """        const prices = it.options.map(o=>parseFloat(o.price.replace('$','')));
        const lo = Math.min(...prices).toFixed(2), hi = Math.max(...prices).toFixed(2);
        rangeLabel = it.options.length+' options · $'+lo+'–$'+hi;
        const bestO = it.options.find(o=>o.best) || it.options[0];
        pickReason = bestO.label+' from '+bestO.brand.split(' · ')[0]+' — best value at '+bestO.store+' ('+bestO.price+').';"""
NEW_RANGE = """        // Une reference choisie dans le fil n'a plus ni prix ni
        // enseigne : son prix viendra du moteur, magasin par magasin.
        // Sans ce filtre, Math.min sur une liste vide rendait "$NaN".
        const prices = it.options
          .map(o => parseFloat(String(o.price || '').replace('$','')))
          .filter(v => v > 0);
        if (prices.length){
          const lo = Math.min(...prices).toFixed(2),
                hi = Math.max(...prices).toFixed(2);
          rangeLabel = it.options.length+' options · $'+lo+'–$'+hi;
        } else {
          rangeLabel = it.options.length+' option'
            +(it.options.length>1?'s':'')+' · priced at checkout';
        }
        const bestO = it.options.find(o=>o.best) || it.options[0];
        pickReason = (bestO.price && bestO.store)
          ? (bestO.label+' from '+bestO.brand.split(' · ')[0]
             +' — best value at '+bestO.store+' ('+bestO.price+').')
          : (bestO.label+' \\u2014 I will look for this one at every store.');"""

# ── 3. Les reglages du foyer partent VRAIMENT avec la demande ────────
OLD_PREFS = """    const _lim=s.limits||{allergies:[],diet:''};
    if((_lim.allergies&&_lim.allergies.length)||_lim.diet){
      hh.preferences={ allergies:_lim.allergies||[], diet:_lim.diet||'none' };
    }"""
NEW_PREFS = """    const _lim=s.limits||{allergies:[],diet:''};
    // preferences ne partait QUE s'il y avait une allergie ou un regime.
    // Les niveaux poses a la main - flexible, preferred, strict -
    // n'ont donc jamais atteint le moteur : le reglage existait des deux
    // cotes et le fil entre les deux n'avait jamais ete tire. Meme
    // classe de panne que l'asyncio et que _priced_only.
    hh.preferences={ allergies:_lim.allergies||[], diet:_lim.diet||'none' };
    if(s.flexPolicy&&Object.keys(s.flexPolicy).length){
      hh.preferences.brand_policy=s.flexPolicy;
    }
    // Les formes retenues : elles valent dans n'importe quel magasin,
    // donc chaque enseigne est cherchee sur le meme type de produit.
    if(s.shapes&&Object.keys(s.shapes).length){
      hh.preferences.need_shape=s.shapes;
    }"""

# ── 4. L'etat, et le chargement au demarrage ─────────────────────────
OLD_STATE = "    flexPolicy: {},"
NEW_STATE = ("    flexPolicy: {},\n"
             "    // {besoin: {form, size, brand, example}} - ce que le foyer a\n"
             "    // choisi, sans prix ni enseigne.\n"
             "    shapes: {},")

OLD_BOOT = "this.loadFlex(); this.loadSpending();"
NEW_BOOT = "this.loadFlex(); this.loadShapes(); this.loadSpending();"


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = [
        ("choix sans magasin", OLD_PICK, NEW_PICK, 1),
        ("apprentissage", OLD_AFTER, NEW_AFTER, 1),
        ("fourchette de prix", OLD_RANGE, NEW_RANGE, 1),
        ("preferences envoyees", OLD_PREFS, NEW_PREFS, 1),
        ("etat", OLD_STATE, NEW_STATE, 1),
        # Au demarrage ET a la connexion : une forme lue une seule fois
        # sur deux laisserait reposer la moitie des questions.
        ("demarrage", OLD_BOOT, NEW_BOOT, 2),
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
    print("OK  la forme est retenue, et les reglages partent enfin")
    return 0


if __name__ == "__main__":
    sys.exit(main())
