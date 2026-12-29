"""Les niveaux de flexibilite existaient dans le code, pas dans l'application.

Depuis le 24 decembre le serveur sait traiter trois niveaux par besoin -
flexible, preferred, strict - et les lit dans
households.preferences.brand_policy au moment d'optimiser. Les endpoints
existent. Rien, nulle part dans l'ecran, ne permettait d'en poser un.

Le reglage arrive donc la ou la question se pose vraiment : dans la
feuille d'un article, a cote de « See what's on the shelf ». C'est le
moment ou le foyer regarde un produit et se demande ce qu'il accepte a sa
place - pas un ecran de preferences visite une fois et jamais relu.

Trois choix, et retaper le meme l'efface : le foyer reprend son silence,
et le moteur redevient libre de deduire du libelle. Un reglage pose fait
autorite sur ce que le modele devine ; ne rien poser n'est pas une
contrainte, c'est une absence de contrainte.

La cle est calculee exactement comme cote serveur - on n'efface que la
quantite et son unite, jamais ce qui definit le produit. « 2% milk » et
« 1% milk » sont deux besoins distincts, et les confondre appliquerait a
l'un un reglage pose pour l'autre.
"""
import json
import sys

PATH = "index.html"

OLD_STATE = "    listFromDevice: false, listOffline: false, listReplacedNotice: false,\n"
NEW_STATE = (OLD_STATE +
             "    // Les niveaux poses par le foyer, ranges par besoin. Lus au\n"
             "    // demarrage ; le serveur les relit de son cote a l'optimisation.\n"
             "    flexPolicy: {},\n")

OLD_HANDLERS = "  _n = 100;\n"
NEW_HANDLERS = """  // ── Flexibilite par article ──────────────────────────────────
  // La cle est portee exactement comme cote serveur : on n'efface que la
  // quantite et son unite, jamais ce qui definit le produit.
  _flexKey(need){
    let s = String(need || '').toLowerCase();
    s = s.replace(/\\b\\d+([.,]\\d+)?\\s*(lb|lbs|oz|g|kg|ml|l|ct|count|pack|pk|gal|gallon|qt|pt|dozen|doz)\\b/g, ' ');
    s = s.replace(/[^a-z0-9% ]+/g, ' ');
    return s.replace(/\\s+/g, ' ').trim();
  }
  _flexOf(name){ return (this.state.flexPolicy || {})[this._flexKey(name)] || ''; }
  loadFlex = async () => {
    try {
      const token = await this.getToken(); if (!token) return;
      const r = await this._fetchT(this._RAILWAY + '/v1/flexibility', {
        headers:{ 'Authorization':'Bearer ' + token } });
      if (!r.ok) return;
      const d = await r.json();
      if (d && d.policy) this.setState({ flexPolicy: d.policy });
    } catch(e) { /* un reglage non lu n'empeche pas de faire ses courses */ }
  };
  // Retaper le meme niveau l'efface.
  setFlex = async (need, level) => {
    const next = (this._flexOf(need) === level) ? '' : level;
    try {
      const token = await this.getToken(); if (!token) return;
      const r = await this._fetchT(this._RAILWAY + '/v1/flexibility', {
        method:'PUT',
        headers:{ 'Authorization':'Bearer ' + token, 'Content-Type':'application/json' },
        body: JSON.stringify({ need, level: next }),
      });
      const d = await r.json().catch(() => null);
      // On adopte la politique renvoyee par le serveur plutot que de
      // deviner sous quelle cle il a range le reglage.
      if (d && d.saved && d.policy) this.setState({ flexPolicy: d.policy });
    } catch(e) { console.warn('kerma:flex', e); }
  };
  _fxStyle(name, want){
    const on = this._flexOf(name) === want;
    return { bg: on ? '#0B7A53' : '#F6F4F0', fg: on ? '#FFFFFF' : '#4A463F',
             bd: on ? '#0B7A53' : 'rgba(17,17,16,.10)' };
  }
  _n = 100;
"""

OLD_AI = """      ai = { ...it, glyph:this.gl(it.name), hasOptions, noOptions:!hasOptions, rangeLabel, pickReason, options,
        inc:()=>this.itemInc(), dec:()=>this.itemDec(), remove:()=>this.removeActive(),
        browse:()=>this.browseShelf(it.name, it.id) };"""

NEW_AI = """      const _fxA = this._fxStyle(it.name, 'flexible');
      const _fxP = this._fxStyle(it.name, 'preferred');
      const _fxS = this._fxStyle(it.name, 'strict');
      ai = { ...it, glyph:this.gl(it.name), hasOptions, noOptions:!hasOptions, rangeLabel, pickReason, options,
        inc:()=>this.itemInc(), dec:()=>this.itemDec(), remove:()=>this.removeActive(),
        browse:()=>this.browseShelf(it.name, it.id),
        fxAny:()=>this.setFlex(it.name,'flexible'),
        fxAnyBg:_fxA.bg, fxAnyFg:_fxA.fg, fxAnyBd:_fxA.bd,
        fxPref:()=>this.setFlex(it.name,'preferred'),
        fxPrefBg:_fxP.bg, fxPrefFg:_fxP.fg, fxPrefBd:_fxP.bd,
        fxStrict:()=>this.setFlex(it.name,'strict'),
        fxStrictBg:_fxS.bg, fxStrictFg:_fxS.fg, fxStrictBd:_fxS.bd };"""

_BTN = ('<button onclick="{{ ai.%s }}" style="flex:1;min-width:0;height:62px;'
        'border-radius:12px;font-size:12.5px;font-weight:700;line-height:1.3;'
        'padding:0 7px;letter-spacing:-.1px;background:{{ ai.%sBg }};'
        'color:{{ ai.%sFg }};border:1px solid {{ ai.%sBd }}">%s</button>')

OLD_SHELF = ('<button onclick="{{ ai.browse }}" style="width:100%;height:48px;'
             'border-radius:14px;background:#EAF5F0;font-size:15px;font-weight:700;'
             'color:#0B7A53;margin-top:18px;letter-spacing:-.2px">'
             'See what\u2019s on the shelf</button>')

NEW_SHELF = (
    '<div style="margin-top:20px">\n'
    '            <div style="font-size:11.5px;font-weight:700;letter-spacing:.4px;'
    'text-transform:uppercase;color:#6E7D76;margin:0 2px 9px">'
    'If this one isn\u2019t there</div>\n'
    '            <div style="display:flex;gap:8px">\n'
    '              ' + _BTN % ('fxAny', 'fxAny', 'fxAny', 'fxAny',
                               'Any equivalent brand') + '\n'
    '              ' + _BTN % ('fxPref', 'fxPref', 'fxPref', 'fxPref',
                               'Prefer this brand') + '\n'
    '              ' + _BTN % ('fxStrict', 'fxStrict', 'fxStrict', 'fxStrict',
                               'This exact product') + '\n'
    '            </div>\n'
    '          </div>\n\n          ' + OLD_SHELF)

OLD_MOUNT = "this.loadProfile(); this.loadTrips(); this._consumeJoin();"
NEW_MOUNT = "this.loadProfile(); this.loadTrips(); this.loadFlex(); this._consumeJoin();"


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = [
        ("etat flexPolicy", OLD_STATE, NEW_STATE),
        ("handlers", OLD_HANDLERS, NEW_HANDLERS),
        ("vue ai", OLD_AI, NEW_AI),
        ("gabarit feuille", OLD_SHELF, NEW_SHELF),
        # Les deux : au demarrage, et au retour d'une connexion.
        ("componentDidMount", OLD_MOUNT, NEW_MOUNT, 2),
    ]
    for entry in pairs:
        name, old = entry[0], entry[1]
        want = entry[3] if len(entry) > 3 else 1
        n = doc.count(old)
        if n != want:
            print(f"RIEN MODIFIE : {name} trouve {n} fois, attendu {want}")
            return 1

    for entry in pairs:
        doc = doc.replace(entry[1], entry[2])

    lines[idx] = json.dumps(doc).replace("/", "\\/") + lines[idx].strip()[end:]
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  trois niveaux posables depuis la feuille d'article")
    return 0


if __name__ == "__main__":
    sys.exit(main())
