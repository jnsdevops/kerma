"""Afficher ce dont la recette a besoin, a cote de ce qu'on achete.

Le backend separe desormais les deux : le modele rend « 6 cloves », et une
regle Python en deduit « 1 paquet ». Mais tant que l'ecran n'affiche que
le paquet, le foyer ne peut toujours rien verifier - « Garlic x1 » ne se
verifie pas mieux que « Garlic x6 ». C'est precisement pour cela que
« Garlic cloves x6 » a vecu quatre jours sans que personne le voie.

Le besoin apparait donc a cote de l'achat, aux deux endroits ou le foyer
regarde une ligne : la liste qu'il emporte, et la fiche qu'il ouvre pour
ajuster la quantite.

  Garlic              6 cloves                     - 1 +
  Chicken drumsticks  2 lb · Foster Farms          - 1 +

Le champ voyage depuis la reponse du chat jusqu'a l'ecran. Sans ces deux
lignes de transport, il serait jete au premier Object.assign.
"""
import json
import sys

PATH = "index.html"

# ── 1. Transporter le besoin depuis la reponse du chat ───────────────
# Deux chemins, streaming et non-streaming : le perdre sur l'un des deux
# ferait disparaitre le besoin une fois sur deux, au hasard.
OLD_BRAND = "if (r.brand) { built.brand = String(r.brand); }"
NEW_BRAND = ("if (r.brand) { built.brand = String(r.brand); }\n"
             "        // Ce que la recette demande (6 cloves), a cote\n"
             "        // de ce qu'on achete. Sans lui, Garlic x1 ne se\n"
             "        // verifie pas plus que Garlic x6.\n"
             "        if (r.need) { built.need = String(r.need).slice(0, 24); }")

# ── 2. Le meme transport sur le chemin « plat reconnu » ──────────────
OLD_DET = """det = (d.ingredients || []).map(x => ({
            name: x.name, qty: x.qty || 1,
            role: x.role === 'side' ? 'side' : 'core',
            sel: x.role !== 'side'
          }));"""
NEW_DET = """det = (d.ingredients || []).map(x => ({
            name: x.name, qty: x.qty || 1, need: x.need || '',
            role: x.role === 'side' ? 'side' : 'core',
            sel: x.role !== 'side'
          }));"""

# ── 3. La liste qu'on emporte ────────────────────────────────────────
OLD_SUB = ("      return { ...i,\n"
           "        sub: i.deferred ? 'Next week \\u2014 not in this trip'\n"
           "           : (o ? o.brand : (unresolved ? 'Tap to choose a type'"
           " : i.aisle)),")
NEW_SUB = (
    "      // Le besoin passe devant le rayon : \u00ab Produce \u00bb\n"
    "      // n'apprend rien, \u00ab 6 cloves \u00bb dit si la quantite a\n"
    "      // cote est la bonne. Il ne chasse aucun avertissement.\n"
    "      const _base = i.deferred ? 'Next week \\u2014 not in this trip'\n"
    "           : (o ? o.brand : (unresolved ? 'Tap to choose a type'"
    " : i.aisle));\n"
    "      const _need = (!i.deferred && i.need) ? String(i.need) : '';\n"
    "      return { ...i,\n"
    "        sub: !_need ? _base\n"
    "           : ((!o && !unresolved) ? _need"
    " : (_need + ' \\u00b7 ' + _base)),")

# ── 4. La fiche qu'on ouvre pour ajuster ─────────────────────────────
OLD_RANGE = "let rangeLabel = it.aisle;"
NEW_RANGE = ("let rangeLabel = (it.need ? (String(it.need) + ' \\u00b7 ') : '')"
             " + it.aisle;")


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = [
        ("transport depuis le chat", OLD_BRAND, NEW_BRAND, 2),
        ("transport plat reconnu", OLD_DET, NEW_DET, 1),
        ("ligne de la liste", OLD_SUB, NEW_SUB, 1),
        ("fiche de l'article", OLD_RANGE, NEW_RANGE, 1),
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
    print("OK  le besoin s'affiche a cote de l'achat")
    return 0


if __name__ == "__main__":
    sys.exit(main())
