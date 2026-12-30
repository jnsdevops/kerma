"""La couleur est reservee au sens.

Les reperes d'article etaient des carres pastel : 46px, rayon 14, un
glyphe de 23px, et une teinte DIFFERENTE a chaque ligne selon le rayon.
Cote a cote, la liste devenait un arc-en-ciel de bonbons - c'est cela
qui fait « application pour enfants », pas l'emoji.

Le defaut n'est pas seulement esthetique. On a passe cette semaine a
faire en sorte que la couleur VEUILLE DIRE quelque chose : le point
ambre sur une ligne dont le prix ne tient pas debout, la barre grise
tant que rien n'est mesure, le vert quand c'est appris. Si chaque ligne
porte deja sa pastille, ces signaux se noient dans le decor.

Une seule surface neutre, donc. Trois reglages changent : la taille
descend, la rondeur se resserre, le glyphe respire. Et une nouvelle
categorie n'obligera jamais a choisir une teinte.

La donnee `tint` reste en place et n'est plus lue a l'ecran. Elle
servira le jour ou une couleur de ligne voudra dire quelque chose.
"""
import json
import sys

PATH = "index.html"
# La meme surface que les champs et les cartes secondaires de Kerma.
NEUTRE = "#F2F0EB"

# (ou, avant, apres)
CARRES = [
    # La liste de courses.
    ("liste",
     'width:46px;height:46px;border-radius:14px;background:{{ it.tint }};'
     'display:flex;align-items:center;justify-content:center;font-size:23px;flex:none',
     'width:38px;height:38px;border-radius:10px;background:' + NEUTRE + ';'
     'display:flex;align-items:center;justify-content:center;font-size:18px;flex:none'),
    # Les lignes d'un recapitulatif.
    ("recapitulatif",
     'width:30px;height:30px;border-radius:9px;background:{{ r.tint }};'
     'display:flex;align-items:center;justify-content:center;flex:none;font-size:15px',
     'width:30px;height:30px;border-radius:8px;background:' + NEUTRE + ';'
     'display:flex;align-items:center;justify-content:center;flex:none;font-size:14px'),
    # Les vignettes de categorie du garde-manger.
    ("vignettes",
     'height:68px;border-radius:14px;background:{{ c.tint }};'
     'display:flex;align-items:center;justify-content:center;font-size:30px;margin-bottom:10px',
     'height:68px;border-radius:10px;background:' + NEUTRE + ';'
     'display:flex;align-items:center;justify-content:center;font-size:24px;margin-bottom:10px'),
]

# Les deux listes du garde-manger, bien garnie et bientot vide : meme
# balisage, deux fois. Les traiter ensemble, sinon une moitie de l'ecran
# resterait pastel.
GARDE_MANGER = (
    'width:52px;height:52px;border-radius:15px;background:{{ s.tint }};'
    'display:flex;align-items:center;justify-content:center;font-size:24px;flex:none',
    'width:44px;height:44px;border-radius:11px;background:' + NEUTRE + ';'
    'display:flex;align-items:center;justify-content:center;font-size:20px;flex:none')

# Et la photo du produit, quand elle existe, prend la meme forme : sans
# cela une ligne chiffree et une ligne qui ne l'est pas ne seraient plus
# alignees.
PHOTOS = (
    'width:52px;height:52px;border-radius:15px;object-fit:contain;'
    'background:#F1EFE9;flex:none',
    'width:44px;height:44px;border-radius:11px;object-fit:contain;'
    'background:' + NEUTRE + ';flex:none')


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    paires = [(n, a, b, 1) for n, a, b in CARRES]
    paires.append(("garde-manger", GARDE_MANGER[0], GARDE_MANGER[1], 2))
    paires.append(("photos", PHOTOS[0], PHOTOS[1], 2))

    for nom, avant, _, attendu in paires:
        n = doc.count(avant)
        if n != attendu:
            print(f"RIEN MODIFIE : {nom} trouve {n} fois, attendu {attendu}")
            return 1

    for _, avant, apres, attendu in paires:
        doc = doc.replace(avant, apres, attendu)

    lines[idx] = json.dumps(doc).replace("/", "\\/") + lines[idx].strip()[end:]
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  la couleur est rendue au sens")
    return 0


if __name__ == "__main__":
    sys.exit(main())
