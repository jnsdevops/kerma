#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Retirer le seul bloc de l'app qui affirme encore ce qu'il ne mesure pas.

Profil, section « How Astride learns about you ». Quatre lignes avec des
pastilles de couleur et un etat : Time spent in-store, Checkout wait by
store & hour, Driving routes & speed, Coupon & brand choices.

Aucune n'est mesuree. Les quatre etats sont calcules a partir d'un seul
nombre, le compte de courses :

    { label:'Driving routes & speed', state: tripN>=1?'Observed':'First trip' }

Avec une course enregistree, Kerma annonce donc au foyer qu'il a OBSERVE
ses itineraires et sa vitesse. Il n'a ni capteur de conduite, ni releve
de trajet, ni mesure de vitesse. Le mot vient de tripN >= 1.

Meme chose pour l'attente en caisse par magasin et par heure, annoncee
« Learning » puis « Calibrating » sans qu'aucune donnee n'existe.

C'est exactement ce qui avait ete retire ailleurs : le commentaire voisin
raconte la suppression du budget hebdomadaire et du score du foyer,
« deux sections entieres alimentees par des constantes ». Ce bloc avait
survecu a ce menage.

Le balisage reste dans git pour le jour ou ces signaux seront reellement
mesures. Ce jour-la, ils se rebranchent sur des donnees, pas sur un
compteur.
"""
import json
import sys

PATH = "index.html"

START = "          <!-- HOW ASTRIDE LEARNS (behavioral calibration) -->"
END = "          <!-- YOUR DATA (privacy) -->"

VALUES_OLD = """      // Plus de prix a la minute : Kerma apprend les arbitrages acceptes,
      // pas un taux horaire (spec 5.3).
      learnTimeValue: tripN >= 1 ? (tripN + (tripN>1?' trips':' trip')) : '—',
      learnTimeSource: tripN>=2 ? 'What you accept, and what you turn down' : 'I’ll learn what you trade time for as you shop',
      learnSignals: [
        { label:'Time spent in-store',        state: tripN>=1?'Observed':'First trip', dot: tripN>=1?'#7DE6B0':'rgba(255,255,255,.3)' },
        { label:'Checkout wait by store & hour', state: tripN>=2?'Calibrating':'Learning', dot: tripN>=2?'#7DE6B0':'#F0CE84' },
        { label:'Driving routes & speed',     state: tripN>=1?'Observed':'First trip', dot: tripN>=1?'#7DE6B0':'rgba(255,255,255,.3)' },
        { label:'Coupon & brand choices',     state: tripN>=1?'Observed':'First trip', dot: tripN>=1?'#7DE6B0':'rgba(255,255,255,.3)' }
      ],
"""
VALUES_NEW = """      // Le bloc « How Astride learns about you » est retire (25/12). Ses
      // quatre signaux n'etaient pas mesures : leur etat se calculait sur
      // le seul compte de courses, si bien qu'une course suffisait a
      // annoncer au foyer que Kerma avait « observe » ses itineraires et
      // sa vitesse. Aucun capteur de conduite n'existe. Le balisage est
      // dans git ; le jour ou ces signaux seront reellement releves, ils
      // se rebrancheront sur des donnees et non sur un compteur.
"""


def main() -> int:
    raw = open(PATH, encoding="utf-8").read()
    start = raw.index('"<!DOCTYPE')
    doc, end = json.JSONDecoder().raw_decode(raw[start:])
    end += start

    a = doc.find(START)
    b = doc.find(END)
    if a < 0 or b < 0 or b <= a:
        print("ERREUR: bornes du bloc introuvables - RIEN MODIFIE")
        return 1
    removed = b - a
    doc = doc[:a] + doc[b:]

    n = doc.count(VALUES_OLD)
    if n != 1:
        print(f"ERREUR: valeurs de rendu trouvees {n} fois - RIEN MODIFIE")
        return 1
    doc = doc.replace(VALUES_OLD, VALUES_NEW)

    out = raw[:start] + json.dumps(doc).replace("/", "\\/") + raw[end:]
    open(PATH, "w", encoding="utf-8").write(out)
    print(f"OK  balisage retire ({removed} caracteres)")
    print("OK  valeurs de rendu retirees")
    return 0


if __name__ == "__main__":
    sys.exit(main())
