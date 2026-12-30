"""Dire au foyer ce que Kerma deduit de lui.

Trois corrections sur l'ecran du foyer.

UNE PHRASE QUI MENTAIT. L'ecran annoncait « Toddlers - rarely changes a
grocery quantity ». Le moteur leur applique 0.4 part, et deux bambins
dans un foyer de trois, c'est 27 % du panier. La phrase datait de
l'epoque ou le moteur additionnait des tetes ; elle n'est plus vraie.

LES NOURRISSONS MANQUAIENT. Un nouveau-ne devait etre saisi comme
bambin, donc compte pour 0.4 part du plat familial - alors qu'il n'en
mange rien. Son lait et ses petits pots sont des articles a lui.

ET SURTOUT : le foyer ne voyait pas le resultat. Il saisissait des
tetes, et Kerma en deduisait des parts sans jamais les montrer. Une
deduction invisible ne se conteste pas, et c'est tout l'interet d'un
systeme qui pretend connaitre un foyer : qu'il dise ce qu'il a compris,
pour qu'on puisse le corriger.

Les equivalents sont repris de app/engine/household.py. Les deux
doivent rester d'accord : si le backend change, cet ecran ment.
"""
import json
import sys

PATH = "index.html"

# ── 1. Les cinq tranches, et des phrases vraies ──────────────────────
OLD_META = """        const META = [
          ['adults',   'Adults',   'Teens eat like adults \\u2014 count them below'],
          ['teens',    'Teens',    'Counted as adult portions'],
          ['kids',     'Children', 'Smaller portions'],
          ['toddlers', 'Toddlers', 'Rarely changes a grocery quantity'],
        ];"""
NEW_META = """        const META = [
          ['adults',   'Adults',   'Teens eat like adults \\u2014 count them below'],
          ['teens',    'Teens',    'Counted as adult portions'],
          ['kids',     'Children', 'About two thirds of an adult portion'],
          // Disait « rarely changes a grocery quantity ». C'etait vrai
          // quand Kerma additionnait des tetes. Deux bambins dans un
          // foyer de trois, c'est 27 % du panier.
          ['toddlers', 'Toddlers', 'A bit under half an adult portion'],
          // Un nouveau-ne saisi comme bambin recevait 0.4 part du plat
          // familial, dont il ne mange rien.
          ['infants',  'Babies',   'Not counted in family meals \\u2014 their food is their own'],
        ];"""

# ── 2. L'etat connait la cinquieme tranche ───────────────────────────
OLD_KEYS = "  _HH_KEYS = ['adults', 'teens', 'kids', 'toddlers'];"
NEW_KEYS = "  _HH_KEYS = ['adults', 'teens', 'kids', 'toddlers', 'infants'];"

OLD_FROM = """  _hhFrom(n){
    const t = Math.max(1, Number(n) || 2);
    return { adults: Math.min(2, t), teens: 0,
             kids: Math.max(0, t - Math.min(2, t)), toddlers: 0 };
  }"""
NEW_FROM = """  _hhFrom(n){
    const t = Math.max(1, Number(n) || 2);
    return { adults: Math.min(2, t), teens: 0,
             kids: Math.max(0, t - Math.min(2, t)), toddlers: 0,
             infants: 0 };
  }
  // Les memes equivalents que app/engine/household.py. Les deux doivent
  // rester d'accord : si le backend change et pas cet ecran, Kerma
  // affiche un nombre de parts qu'il n'utilise pas.
  _HH_PORTIONS = { adults:1, teens:1, kids:0.7, toddlers:0.4, infants:0 };
  _hhEaters(c){
    const n = this._HH_KEYS.reduce(
      (t, k) => t + (Number(c[k]) || 0) * (this._HH_PORTIONS[k] || 0), 0);
    return Math.round(Math.max(1, n) * 10) / 10;
  }"""

OLD_LABEL = """    const L = { adults:'adult', teens:'teen', kids:'child', toddlers:'toddler' };
    const P = { adults:'adults', teens:'teens', kids:'children', toddlers:'toddlers' };"""
NEW_LABEL = """    const L = { adults:'adult', teens:'teen', kids:'child',
                toddlers:'toddler', infants:'baby' };
    const P = { adults:'adults', teens:'teens', kids:'children',
                toddlers:'toddlers', infants:'babies' };"""

OLD_SUM = """        const L = { adults:'adult', teens:'teen', kids:'child', toddlers:'toddler' };
        const Pl = { adults:'adults', teens:'teens', kids:'children', toddlers:'toddlers' };
        const parts = ['adults','teens','kids','toddlers']
          .filter(k => Number(c[k]) > 0)"""
NEW_SUM = """        const L = { adults:'adult', teens:'teen', kids:'child',
                    toddlers:'toddler', infants:'baby' };
        const Pl = { adults:'adults', teens:'teens', kids:'children',
                     toddlers:'toddlers', infants:'babies' };
        // Un tableau litteral, pas this._HH_KEYS : dans cette fonction
        // anonyme du modele de vue, this n'est pas le composant.
        const parts = ['adults','teens','kids','toddlers','infants']
          .filter(k => Number(c[k]) > 0)"""

# ── 3. Montrer la deduction, pour qu'elle soit contestable ───────────
# Le meme objet par defaut vit dans hhRows ET dans hhSummary. Les deux
# doivent apprendre les nourrissons : n'en corriger qu'un donnerait deux
# comptes differents du meme foyer sur le meme ecran.
OLD_ROWS_DEFAULT = """          : { adults: Math.min(2, t0), teens: 0,
              kids: Math.max(0, t0 - Math.min(2, t0)), toddlers: 0 };"""
NEW_ROWS_DEFAULT = """          : { adults: Math.min(2, t0), teens: 0,
              kids: Math.max(0, t0 - Math.min(2, t0)), toddlers: 0,
              infants: 0 };"""

OLD_VM_PEOPLE = "      isPeople: screen === 'people',"
NEW_VM_PEOPLE = """      // Ce que Kerma DEDUIT du foyer. Une deduction invisible ne se
      // conteste pas, et c'est tout l'interet d'un systeme qui pretend
      // connaitre un foyer : qu'il dise ce qu'il a compris.
      hhEaters: (() => {
        const t0 = Math.max(1, Number(s.household) || 2);
        const c = (s.hhComp && typeof s.hhComp.adults === 'number') ? s.hhComp
          : { adults: Math.min(2, t0), teens: 0,
              kids: Math.max(0, t0 - Math.min(2, t0)), toddlers: 0,
              infants: 0 };
        const P = { adults:1, teens:1, kids:0.7, toddlers:0.4, infants:0 };
        const raw = ['adults','teens','kids','toddlers','infants']
          .reduce((t, k) => t + (Number(c[k]) || 0) * P[k], 0);
        const n = Math.round(Math.max(1, raw) * 10) / 10;
        return 'Astride cooks for about ' + n
             + (n === 1 ? ' adult portion' : ' adult portions');
      })(),
      isPeople: screen === 'people',"""

OLD_NOTE = ('Astride sizes every quantity from this. A teenager eats like an '
            'adult &#8212; counting them separately is what stops her from '
            'buying for four when six of you sit down.</div>')
NEW_NOTE = (OLD_NOTE +
            '\n            <div style="font-size:13.5px;font-weight:600;'
            'color:#0B7A53;letter-spacing:-.2px;padding:0 2px 16px">'
            '{{ hhEaters }}</div>')


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = [
        ("cles", OLD_KEYS, NEW_KEYS, 1),
        ("composition par defaut", OLD_FROM, NEW_FROM, 1),
        ("libelles", OLD_LABEL, NEW_LABEL, 1),
        ("defaut de composition", OLD_ROWS_DEFAULT, NEW_ROWS_DEFAULT, 2),
        ("tranches", OLD_META, NEW_META, 1),
        ("resume", OLD_SUM, NEW_SUM, 1),
        ("modele de vue", OLD_VM_PEOPLE, NEW_VM_PEOPLE, 1),
        ("note de l'ecran", OLD_NOTE, NEW_NOTE, 1),
    ]

    for name, old, _, want in pairs:
        n = doc.count(old)
        if n != want:
            print(f"RIEN MODIFIE : {name} trouve {n} fois, attendu {want}")
            return 1

    for _, old, new, want in pairs:
        doc = doc.replace(old, new, want)

    lines[idx] = json.dumps(doc).replace("/", "\\/") + lines[idx].strip()[end:]
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  le foyer voit ce que Kerma deduit de lui")
    return 0


if __name__ == "__main__":
    sys.exit(main())
