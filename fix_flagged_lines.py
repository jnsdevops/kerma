"""Montrer la ligne dont le prix ne tient pas debout.

Le 29/12, « Garlic cloves x6 - $107.94 » chez Walmart s'affichait avec la
meme assurance que $0.93 de coriandre, et entrait dans un total de $161.16
oppose aux $64.55 de Ralphs. Le backend sait maintenant la reperer ; cet
ecran-ci la jetait avec le reste de la reponse.

Trois ajouts, et rien de plus :

  - la ligne signalee porte un point d'alerte a cote de son montant, pour
    qu'on sache LAQUELLE sans lire la bande ;
  - une bande sous la liste dit pourquoi, avec les deux montants, pour
    que le foyer puisse verifier lui-meme ;
  - sous le sous-total, la comparaison a nombre de lignes egal.

Le montant reel reste affiche partout. Un prix releve est un fait.
"""
import json
import sys

PATH = "index.html"

# ── 1. Porter les champs jusqu'a la vue ──────────────────────────────
OLD_ONLINE = """      priced: st.priced !== false,
      lines: st.lines || [],
      etaTxt: ONLINE_ETA[st.id] || (st.total_minutes + ' min'),"""
NEW_ONLINE = """      priced: st.priced !== false,
      lines: st.lines || [],
      // Ce que le relecteur de prix a trouve. Le jeter ici, c'est laisser
      // $107.94 d'ail entrer dans un total sans un mot.
      flagged: st.flagged || [],
      comparableTotal: (typeof st.comparable_total === 'number')
        ? st.comparable_total : null,
      comparableItems: st.comparable_items || 0,
      etaTxt: ONLINE_ETA[st.id] || (st.total_minutes + ' min'),"""

OLD_INSTORE = """        id: BID_TO_FID[st.id] || st.id,
        name: st.name + ' · ' + st.city,
        mode: 'in-store',"""
NEW_INSTORE = """        id: BID_TO_FID[st.id] || st.id,
        name: st.name + ' · ' + st.city,
        mode: 'in-store',
        flagged: st.flagged || [],
        comparableTotal: (typeof st.comparable_total === 'number')
          ? st.comparable_total : null,
        comparableItems: st.comparable_items || 0,"""

# ── 2. Marquer la ligne concernee ────────────────────────────────────
OLD_MAP = """    let _onLinesSum = 0, _onLinesPriced = 0;
    const onlineItems = items.map(i => {
      const l = _onByName[String(i.name||'').toLowerCase().trim()];"""
NEW_MAP = """    let _onLinesSum = 0, _onLinesPriced = 0;
    // Les besoins dont le prix ne tient pas debout chez CE marchand.
    const _onFlag = {};
    ((onlineWinner && onlineWinner.flagged) || []).forEach(f => {
      if (f && f.name) _onFlag[String(f.name).toLowerCase().trim()] = f;
    });
    const onlineItems = items.map(i => {
      const l = _onByName[String(i.name||'').toLowerCase().trim()];"""

OLD_ROW = """        sub: (l && l.matched_name) ? l.matched_name : i.aisle,
        price: (l && typeof l.price === 'number')
          ? ('$' + (l.price * q).toFixed(2))
          : ((o && o.price && o.source) ? o.price : '\\u2014') };"""
NEW_ROW = """        sub: (l && l.matched_name) ? l.matched_name : i.aisle,
        // Un montant signale ne doit pas se lire comme les autres.
        odd: !!_onFlag[String(i.name||'').toLowerCase().trim()],
        price: (l && typeof l.price === 'number')
          ? ('$' + (l.price * q).toFixed(2))
          : ((o && o.price && o.source) ? o.price : '\\u2014') };"""

# ── 3. La bande, et la comparaison a nombre de lignes egal ───────────
OLD_BAND_VM = """    const onBasketMismatchText = onBasketMismatch"""
NEW_BAND_VM = """    // Ce que le relecteur dit de ce marchand, en une phrase par ligne.
    const _onFlags = (onlineWinner && onlineWinner.flagged) || [];
    const onHasOdd = _onFlags.length > 0;
    const onOddText = _onFlags.map(f => f && f.note).filter(Boolean).join(' ');
    // Le meme nombre de lignes de chaque cote, sinon ce n'est pas une
    // comparaison. Le montant est mesure, pas corrige : c'est la somme
    // des lignes que personne ne conteste.
    const _onCmp = (onlineWinner && typeof onlineWinner.comparableTotal === 'number')
      ? onlineWinner.comparableTotal : null;
    const onHasCmp = onHasOdd && _onCmp !== null;
    const onCmpLabel = onHasCmp
      ? ('Like for like, on the '
         + (onlineWinner.comparableItems || 0) + ' lines that hold up')
      : '';
    const onCmpAmount = onHasCmp ? ('$' + _onCmp.toFixed(2)) : '';
    const onBasketMismatchText = onBasketMismatch"""

OLD_VM_OUT = "      onlineItems, tripSavedLabel,"
NEW_VM_OUT = "      onHasOdd, onOddText, onHasCmp, onCmpLabel, onCmpAmount,\n      onlineItems, tripSavedLabel,"

# ── 4. Le rendu ──────────────────────────────────────────────────────
OLD_PRICE_SPAN = ('<span style="font-size:15px;font-weight:700;color:#111110;'
                  'letter-spacing:-.3px">{{ o.price }}</span>')
NEW_PRICE_SPAN = ('<sc-if value="{{ o.odd }}" hint-placeholder-val="{{ false }}">'
                  '<span style="font-size:13px;color:#B2803A;margin-right:-4px">'
                  '\u25cf</span></sc-if>'
                  '<span style="font-size:15px;font-weight:700;color:#111110;'
                  'letter-spacing:-.3px">{{ o.price }}</span>')

OLD_AFTER_LIST = """          <sc-if value="{{ onBasketMismatch }}" hint-placeholder-val="{{ false }}">"""
NEW_AFTER_LIST = """          <sc-if value="{{ onHasOdd }}" hint-placeholder-val="{{ false }}">
          <div style="display:flex;gap:10px;background:#FBF1D8;border-radius:14px;padding:13px 15px;margin-top:12px">
            <span style="color:#6B5A2E;font-size:14px;line-height:1.35">\u25cf</span>
            <span style="font-size:13.5px;font-weight:500;color:#6B5A2E;letter-spacing:-.1px;line-height:1.45">{{ onOddText }}</span>
          </div>
          </sc-if>
          <sc-if value="{{ onBasketMismatch }}" hint-placeholder-val="{{ false }}">"""

OLD_SUBTOTAL = ('<div style="display:flex;justify-content:space-between;'
                'margin-bottom:10px"><span style="font-size:14.5px;'
                'font-weight:500;color:#4A463F">Coupons</span>')
NEW_SUBTOTAL = ('<sc-if value="{{ onHasCmp }}" hint-placeholder-val="{{ false }}">'
                '<div style="display:flex;justify-content:space-between;'
                'margin-bottom:10px;gap:14px">'
                '<span style="font-size:13.5px;font-weight:500;color:#8A857D;'
                'line-height:1.35">{{ onCmpLabel }}</span>'
                '<span style="font-size:14.5px;font-weight:600;color:#8A857D;'
                'white-space:nowrap">{{ onCmpAmount }}</span></div></sc-if>'
                '<div style="display:flex;justify-content:space-between;'
                'margin-bottom:10px"><span style="font-size:14.5px;'
                'font-weight:500;color:#4A463F">Coupons</span>')


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = [
        ("mapping en ligne", OLD_ONLINE, NEW_ONLINE),
        ("mapping en magasin", OLD_INSTORE, NEW_INSTORE),
        ("entree de la boucle", OLD_MAP, NEW_MAP),
        ("ligne de produit", OLD_ROW, NEW_ROW),
        ("vue de la bande", OLD_BAND_VM, NEW_BAND_VM),
        ("sortie du modele de vue", OLD_VM_OUT, NEW_VM_OUT),
        ("montant de la ligne", OLD_PRICE_SPAN, NEW_PRICE_SPAN),
        ("bande sous la liste", OLD_AFTER_LIST, NEW_AFTER_LIST),
        ("carte du sous-total", OLD_SUBTOTAL, NEW_SUBTOTAL),
    ]

    for name, old, _ in pairs:
        n = doc.count(old)
        if n != 1:
            print(f"RIEN MODIFIE : {name} trouve {n} fois, attendu 1")
            return 1

    for _, old, new in pairs:
        doc = doc.replace(old, new)

    lines[idx] = json.dumps(doc).replace("/", "\\/") + lines[idx].strip()[end:]
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  la ligne aberrante se voit, et la comparaison se dit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
