"""Un compte, plusieurs appareils : annoncer sa version avant d'ecrire.

11 articles sur le telephone, 27 sur le portable, meme compte. L'onglet
du portable etait reste ouvert sur la liste de la veille. Sans arbitrage,
le dernier qui enregistre gagne : le portable renvoie ses 27 articles
perimes et efface les 11 du telephone, sans que rien ne le signale.

Le serveur sait desormais refuser - il rend un 409 et sa propre liste
quand la version annoncee n'est plus la sienne. Encore faut-il que le
client l'annonce, et qu'il sache quoi faire du refus.

Ce que fait ce patch :

  - loadList retient l'updated_at recu ;
  - saveList l'annonce a chaque enregistrement ;
  - sur un 409, l'appareil ADOPTE la liste du serveur au lieu d'insister,
    et le foyer en est informe.

Adopter plutot que fusionner est un choix. Un appareil perime ne sait pas
ce que le foyer a change ailleurs : reinjecter son instantane
ressusciterait des articles supprimes. Perdre une modification locale non
enregistree dans une course rare vaut mieux que detruire seize articles
en silence - et on le dit, au lieu de le cacher.
"""
import json
import sys

PATH = "index.html"

OLD_LOAD = """const data = await resp.json();
      const saved = (data.list && Array.isArray(data.list.items)) ? data.list.items : null;"""

NEW_LOAD = """const data = await resp.json();
      const saved = (data.list && Array.isArray(data.list.items)) ? data.list.items : null;
      // La version sur laquelle cet appareil s'appuie desormais. Elle
      // repart au serveur a chaque enregistrement : c'est elle qui lui
      // permet de refuser une ecriture venue d'un appareil en retard.
      this._listVersion = (data.list && data.list.updated_at) || '';"""

OLD_SAVE = """  saveList = async () => {
    if (!this.state.session) return;
    try {
      const token = await this.getToken();
      await this._fetchT(this._RAILWAY+'/v1/lists/active', {
        method:'PUT',
        headers:{'Authorization':'Bearer '+token, 'Content-Type':'application/json'},
        body: JSON.stringify({ items: this.state.items || [] }),
      });
    } catch(e) { console.warn('kerma:saveList', e); }
  };"""

NEW_SAVE = """  saveList = async () => {
    if (!this.state.session) return;
    try {
      const token = await this.getToken();
      const resp = await this._fetchT(this._RAILWAY+'/v1/lists/active', {
        method:'PUT',
        headers:{'Authorization':'Bearer '+token, 'Content-Type':'application/json'},
        body: JSON.stringify({ items: this.state.items || [],
                               base_updated_at: this._listVersion || '' }),
      });

      // 409 : la liste a change sur un autre appareil depuis la derniere
      // lecture de celui-ci. Le serveur a refuse l'ecriture et rend la
      // sienne.
      if (resp.status === 409) {
        const body = await resp.json().catch(() => null);
        const theirs = body && body.list;
        if (theirs && Array.isArray(theirs.items)) {
          // On ADOPTE. Cet appareil ne sait pas ce que le foyer a change
          // ailleurs ; reinjecter son instantane ressusciterait des
          // articles supprimes. On prend la liste du serveur et on le dit,
          // plutot que de perdre en silence le travail de l'autre appareil.
          this._listVersion = theirs.updated_at || '';
          this.setState({ items: theirs.items, listFromDevice: false,
                          listReplacedNotice: true });
          console.warn('kerma:saveList conflict, adopted server list',
                       theirs.items.length);
        }
        return;
      }

      if (resp.ok) {
        const d = await resp.json().catch(() => null);
        if (d && d.updated_at) this._listVersion = d.updated_at;
      }
    } catch(e) { console.warn('kerma:saveList', e); }
  };"""


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = (("loadList", OLD_LOAD, NEW_LOAD), ("saveList", OLD_SAVE, NEW_SAVE))
    for name, old, _ in pairs:
        n = doc.count(old)
        if n != 1:
            print(f"RIEN MODIFIE : {name} trouve {n} fois, attendu 1")
            return 1

    for _, old, new in pairs:
        doc = doc.replace(old, new)

    tail = lines[idx].strip()[end:]
    lines[idx] = json.dumps(doc).replace("/", "\\/") + tail
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  l'appareil annonce sa version et adopte en cas de conflit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
