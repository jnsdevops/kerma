"""Attendre vraiment le reveil avant de demander le travail.

Le ping de reveil ajoute dimanche soir ne reveillait rien d'utile : il
abandonnait au bout de 15 secondes, alors que l'hebergement gratuit met
jusqu'a une minute a se lever. La demande d'optimisation partait donc
vers une machine encore endormie et depensait ses 90 secondes a attendre
le reveil au lieu de calculer - puis abandonnait, exactement comme avant.

Le ping insiste maintenant jusqu'a ce que le serveur reponde, six
tentatives au plus. Les 90 secondes de l'optimisation sont alors
consacrees au calcul, qui est ce a quoi elles servent.

C'est un contournement, pas une solution : la solution tient en sept
dollars par mois chez Render, qui suppriment l'endormissement. Tant que
le service dort, la premiere optimisation apres un creux coutera une
minute d'attente, quoi qu'on fasse cote client.
"""
import json
import sys

PATH = "index.html"

OLD = """  _warm = async () => {
    try { await this._fetchT(this._RAILWAY + '/health', { method:'GET' }); }
    catch(e) {}
  };"""

NEW = """  _warm = async () => {
    // Un seul ping de 15 s ne suffisait pas : le reveil prend jusqu'a une
    // minute, le ping abandonnait avant, et la vraie demande partait
    // quand meme vers une machine endormie - y laissant son propre budget
    // au lieu de le consacrer au calcul. On insiste jusqu'a la reponse.
    for (let i = 0; i < 6; i++) {
      try {
        const r = await this._fetchT(this._RAILWAY + '/health', { method:'GET' });
        if (r && r.ok) return true;
      } catch(e) {}
      await new Promise((res) => setTimeout(res, 2000));
    }
    return false;
  };"""


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    n = doc.count(OLD)
    if n != 1:
        print(f"RIEN MODIFIE : _warm trouve {n} fois, attendu 1")
        return 1

    doc = doc.replace(OLD, NEW)
    tail = lines[idx].strip()[end:]
    lines[idx] = json.dumps(doc).replace("/", "\\/") + tail
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  le reveil attend reellement la reponse du serveur")
    return 0


if __name__ == "__main__":
    sys.exit(main())
