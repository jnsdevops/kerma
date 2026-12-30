"""Un plan appartient a son canal.

Question du 29 decembre : que se passe-t-il quand un foyer optimise en
in-store puis change d'avis ? Reponse trouvee dans le code : rien n'est
prevu. Le seul retour vers l'ecran de choix efface `pickedOnlineId`, et
rien d'autre.

Deux fautes silencieuses en sortaient.

La premiere traverse jusqu'au ticket. `_expectedFromPlan()` lit
`storeComparison`, que chooseOnline n'efface jamais :

    in-store -> changement d'avis -> online -> passage de main -> ticket

La reconciliation compare alors le ticket d'une commande EN LIGNE au plan
d'une course EN MAGASIN. C'est precisement la comparaison inter-canaux que
le produit s'interdit, obtenue sans que personne l'ait decidee.

La seconde est `pendingSaved`, pose par un canal et enregistre sur la
course de l'autre. L'economie mesuree - le coeur du produit - devenait
fausse en silence.

Correction : une seule declaration de ce qui appartient au PLAN, et les
deux chemins la vident. Ce qui appartient au BESOIN survit - la liste, les
quantites, les refus, la flexibilite, les formes retenues. Ces deux-la ne
doivent jamais se melanger, et c'est maintenant ecrit a un seul endroit.

Origine commune avec l'asyncio, _priced_only et brand_policy jamais transmis :
un etat pose d'un cote et jamais nettoye de l'autre. Aucun test existant ne
parcourt deux chemins de suite.
"""
import json
import sys

PATH = "index.html"

# ── 1. La declaration unique ─────────────────────────────────────────
OLD_DECL = "  chooseInstore = async () => {"
NEW_DECL = """  // Tout ce qui appartient au PLAN, et meurt avec lui quand le foyer
  // change de canal. Ce qui appartient au BESOIN n'est pas ici et ne
  // doit jamais y entrer : la liste, les quantites, les refus de
  // produits, les niveaux de flexibilite, les formes retenues. Le foyer
  // change de maniere de faire ses courses, pas d'avis sur ses besoins.
  //
  // Un seul endroit, parce que la faute d'origine etait d'avoir deux
  // chemins qui nettoyaient chacun la moitie de l'autre.
  _CHANNEL_STATE = {
    // Les deux comparaisons. storeComparison nourrit _expectedFromPlan,
    // donc le laisser traîner fait reconcilier un ticket en ligne
    // contre un plan en magasin.
    storeComparison: null, onlineComparison: null,
    _apiResult: null, pickedOnlineId: null,
    // Les concessions tranchees contre les rayons d'une enseigne.
    subs: [], subRefused: {}, subsDone: false,
    packs: [], packRefused: {},
    // L'economie annoncee appartient au plan qui l'a calculee.
    pendingSaved: 0,
    // Ce que le plan disait du panier.
    itemsCounted: null, itemsElsewhere: 0, unmatchedNames: [],
    noPlanReason: '',
    // Les coches d'une course commencee dans les rayons. Elles ne
    // veulent plus rien dire une fois le canal change.
    checked: {},
  };
  // Vide le plan precedent et retient le canal. Appele par les DEUX
  // chemins : c'est la seule chose qui garantit qu'aucun reste d'un
  // canal n'atteigne l'autre.
  _startPlan = (mode) => {
    this._tripStore = '';
    this._tripTotal = 0;
    return { ...this._CHANNEL_STATE, planMode: mode };
  };
  chooseInstore = async () => {"""

# ── 2. Les deux chemins l'utilisent ──────────────────────────────────
OLD_IN = """    this._trail('chooseInstore START');
    this.setState({ flow:'optimizing', planMode:'instore' });"""
NEW_IN = """    this._trail('chooseInstore START');
    this.setState({ ...this._startPlan('instore'), flow:'optimizing' });"""

OLD_ON = """  chooseOnline = async () => {
    this.setState({ flow:'optimizingOnline', planMode:'online' });"""
NEW_ON = """  chooseOnline = async () => {
    this.setState({ ...this._startPlan('online'), flow:'optimizingOnline' });"""

# ── 3. Changer d'avis depuis l'ecran de decision ─────────────────────
# Le chemin existait - revenir a la liste et reappuyer sur Optimize -
# mais rien ne le disait. Possible n'est pas trouvable.
OLD_OPT = """  optimize = () => { if(!this.state.items.length) return;
    // Sinon le service choisi la derniere fois collerait a la nouvelle course.
    this.setState({ flow:'mode', pickedOnlineId:null }); };"""
NEW_OPT = """  optimize = () => { if(!this.state.items.length) return;
    // Sinon le service choisi la derniere fois collerait a la nouvelle course.
    this.setState({ flow:'mode', pickedOnlineId:null }); };
  // Changer de maniere de faire ses courses, depuis le plan lui-meme.
  // Le chemin existait deja - revenir a la liste et reappuyer sur
  // Optimize - mais rien ne le disait : possible n'est pas trouvable.
  //
  // On ne confirme que si l'abandon coute quelque chose. Confirmer un
  // abandon gratuit apprend au foyer a cliquer « oui » sans lire.
  changeChannel = () => {
    const s = this.state;
    const ticked = Object.keys(s.checked || {})
      .filter(k => (s.checked || {})[k]).length;
    if (ticked) {
      const ok = window.confirm(
        'You have ' + ticked + (ticked === 1 ? ' item' : ' items')
        + ' ticked off in the aisles. Switching clears them and starts a '
        + 'new plan. Your list stays as it is.');
      if (!ok) return;
    }
    this.setState({ flow: 'mode', pickedOnlineId: null });
  };"""

OLD_VM = "      chooseInstore:this.chooseInstore, chooseOnline:this.chooseOnline,"
NEW_VM = ("      chooseInstore:this.chooseInstore, chooseOnline:this.chooseOnline,\n"
          "      changeChannel:this.changeChannel,\n"
          "      channelLabel: (s.planMode === 'online')\n"
          "        ? 'Shop in a store instead' : 'Get it delivered instead',")


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = [
        ("declaration", OLD_DECL, NEW_DECL, 1),
        ("chemin in-store", OLD_IN, NEW_IN, 1),
        ("chemin online", OLD_ON, NEW_ON, 1),
        ("changer d'avis", OLD_OPT, NEW_OPT, 1),
        ("modele de vue", OLD_VM, NEW_VM, 1),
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
    print("OK  un plan appartient a son canal")
    return 0


if __name__ == "__main__":
    sys.exit(main())
