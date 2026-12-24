#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Le panier Walmart qui se remplit tout seul.

Le probleme que Jean Noel pose depuis le debut : apres l'optimisation, il
faut encore ressaisir la liste sur le site du marchand. Si on en est la,
on a echoue.

Walmart n'expose aucune API de panier aux tiers. Mais il documente une
URL qui depose des articles dans le panier du foyer, sans compte affilie
et sans approbation :

    https://www.walmart.com/sc/cart/addToCart?items=ITEMID_QTY,ITEMID_QTY

Elle n'accepte que l'itemId - ni UPC, ni nom de produit. Le backend le
releve desormais (prices.py) et le transporte jusqu'a la ligne du plan
(optimizer.py). Ici on le porte jusqu'au bouton.

Deux regles que ce patch tient :

  - Un article dont Kerma n'a pas releve l'identifiant n'entre pas dans
    le lien : Walmart renverrait le foyer vers sa page d'accueil. Le
    presse-papier garde la liste entiere, comme avant.

  - L'ecran dit combien d'articles partent reellement. « 6 of 8 » est une
    verite utile ; un lien silencieux qui en perd deux ne l'est pas.

Le panier du marchand passe avant le relais Instacart : c'est le bon
magasin et ce sont les prix que Kerma vient d'annoncer. Un relais tiers
choisit le produit et laisse le foyer choisir l'enseigne, donc le total
annonce ne serait plus celui paye.
"""
import json
import sys

PATH = "index.html"

OLD_ROW = (
    "        unit: i.unit || 'ct',\n"
    "        brand: (o && o.brand) || (l && l.brand) || '',\n"
    "        display: (l && l.matched_name) || '',"
)
NEW_ROW = (
    "        unit: i.unit || 'ct',\n"
    "        brand: (o && o.brand) || (l && l.brand) || '',\n"
    "        display: (l && l.matched_name) || '',\n"
    "        // La seule cle que l'URL de panier Walmart accepte.\n"
    "        itemId: (l && l.item_id) || '',"
)

OLD_NOTE = (
    "    const placeOrderLabel = _onSite ? ('Open ' + _onShort)\n"
    "                                    : ('Copy my list for ' + _onShort);\n"
    "    const placeOrderNote = _onSite\n"
    "      ? ('I can\\u2019t fill their cart for you \\u2014 your list is copied.'\n"
    "         + ' Paste or re-add it on ' + _onShort + '.')\n"
    "      : ('I don\\u2019t have a link for ' + _onShort\n"
    "         + ' \\u2014 your list is copied. Open their site or app yourself.');"
)
NEW_NOTE = (
    "    // Walmart n'a pas d'API de panier, mais il documente une URL qui\n"
    "    // depose les articles dans le panier du foyer, sans compte affilie.\n"
    "    // Elle n'accepte que l'itemId : un article dont on n'a pas releve\n"
    "    // l'identifiant renverrait le foyer vers la page d'accueil, donc il\n"
    "    // n'y entre pas. Le presse-papier garde la liste entiere.\n"
    "    const _wmIds = (String(_onSite).indexOf('walmart.com') !== -1)\n"
    "      ? onlineItems.filter(o => o && o.itemId)\n"
    "                   .map(o => String(o.itemId) + '_' + (Number(o.qty) || 1))\n"
    "      : [];\n"
    "    const _wmCart = _wmIds.length\n"
    "      ? ('https://www.walmart.com/sc/cart/addToCart?items=' + _wmIds.join(','))\n"
    "      : '';\n"
    "    const placeOrderLabel = _wmCart\n"
    "      ? ('Fill my ' + _onShort + ' cart')\n"
    "      : (_onSite ? ('Open ' + _onShort)\n"
    "                 : ('Copy my list for ' + _onShort));\n"
    "    // Combien d'articles partent vraiment. Un lien qui en perd deux en\n"
    "    // silence est exactement ce qu'on s'interdit.\n"
    "    const placeOrderNote = _wmCart\n"
    "      ? ((_wmIds.length >= onlineItems.length)\n"
    "          ? ('I\\u2019ll put all ' + _wmIds.length + ' items in your '\n"
    "             + _onShort + ' cart. You review and pay there.')\n"
    "          : ('I\\u2019ll put ' + _wmIds.length + ' of ' + onlineItems.length\n"
    "             + ' items in your ' + _onShort + ' cart \\u2014 I don\\u2019t have '\n"
    "             + _onShort + ' ids for the rest. Your full list is copied.'))\n"
    "      : (_onSite\n"
    "          ? ('I can\\u2019t fill their cart for you \\u2014 your list is copied.'\n"
    "             + ' Paste or re-add it on ' + _onShort + '.')\n"
    "          : ('I don\\u2019t have a link for ' + _onShort\n"
    "             + ' \\u2014 your list is copied. Open their site or app yourself.'));"
)

OLD_CALL = "        this.handoffOnline(onlineItems, _onShort, _onSite, _w);"
NEW_CALL = "        this.handoffOnline(onlineItems, _onShort, _onSite, _w, _wmCart);"

OLD_SIG = "  handoffOnline = async (rows, label, site, win) => {"
NEW_SIG = "  handoffOnline = async (rows, label, site, win, cartUrl) => {"

OLD_GO_END = (
    "      } catch (e) { /* fenetre refusee */ }\n"
    "    };\n"
    "    let url = '';"
)
NEW_GO_END = (
    "      } catch (e) { /* fenetre refusee */ }\n"
    "    };\n"
    "    // Le panier du marchand passe avant tout relais : c'est le bon\n"
    "    // magasin, et ce sont les prix que Kerma vient d'annoncer. Un\n"
    "    // relais tiers choisit le produit et laisse le foyer choisir\n"
    "    // l'enseigne, donc le total annonce ne serait plus celui paye.\n"
    "    if (cartUrl) { this.setState({ onlineHandoff: 'cart' }); go(cartUrl); return; }\n"
    "    let url = '';"
)

EDITS = [
    ("itemId sur la ligne", OLD_ROW, NEW_ROW),
    ("libelle et note du bouton", OLD_NOTE, NEW_NOTE),
    ("appel de handoffOnline", OLD_CALL, NEW_CALL),
    ("signature de handoffOnline", OLD_SIG, NEW_SIG),
    ("priorite au panier marchand", OLD_GO_END, NEW_GO_END),
]


def main() -> int:
    raw = open(PATH, encoding="utf-8").read()
    start = raw.index('"<!DOCTYPE')
    doc, end = json.JSONDecoder().raw_decode(raw[start:])
    end += start

    for label, old, new in EDITS:
        n = doc.count(old)
        if n != 1:
            print(f"ERREUR: ancre « {label} » trouvee {n} fois - RIEN MODIFIE")
            return 1
        doc = doc.replace(old, new)

    out = raw[:start] + json.dumps(doc).replace("/", "\\/") + raw[end:]
    open(PATH, "w", encoding="utf-8").write(out)
    for label, _, _ in EDITS:
        print(f"OK  {label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
