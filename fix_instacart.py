import json, sys
P = "index.html"
src = open(P, encoding="utf-8").read()
i = src.find('"<!DOCTYPE'); tpl, end = json.JSONDecoder().raw_decode(src[i:])
head, tail = src[:i], src[i+end:]
if "handoffOnline" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

E = []

E.append(("  openDirections = () => {",
"""  // Passer la liste a Instacart au lieu de la faire ressaisir. Tant que
  // INSTACART_API_KEY n'est pas pose dans l'environnement, la route repond
  // configured:false et on retombe exactement sur le comportement d'avant -
  // liste copiee, site ouvert. Aucune promesse n'est faite d'ici la.
  handoffOnline = async (rows, label, site, win) => {
    const go = (u) => {
      try {
        if (win && !win.closed) { win.location.href = u; }
        else { window.open(u, '_blank', 'noopener'); }
      } catch (e) { /* fenetre refusee */ }
    };
    const UNIT = { lb: 'lb', oz: 'oz', ct: 'each' };
    let url = '';
    try {
      const token = await this.getToken();
      if (token) {
        const r = await this._fetchT(this._RAILWAY + '/v1/instacart/create-list', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json',
                     'Authorization': 'Bearer ' + token },
          body: JSON.stringify({
            title: 'Kerma \\u2014 ' + (label || 'shopping list'),
            items: (rows || []).filter(o => o && o.name).map(o => ({
              name: String(o.name),
              qty: Number(o.qty) || 1,
              unit: UNIT[String(o.unit || 'ct').toLowerCase()] || 'each',
            })),
          }),
        });
        if (r.ok) {
          const d = await r.json();
          if (d && d.configured && d.url) url = d.url;
        }
      }
    } catch (e) { url = ''; }
    if (url) { this.setState({ onlineHandoff: 'list' }); go(url); return; }
    // Pas de liste : on ouvre le site, et la liste reste dans le
    // presse-papier. L'onglet vide se ferme plutot que de rester beant.
    this.setState({ onlineHandoff: 'copy' });
    if (site) { go(site); }
    else if (win && !win.closed) { try { win.close(); } catch (e) {} }
  };
  openDirections = () => {"""))

E.append(("""      placeOrder: () => {
        this._copyText(_onCartText);
        if (_onSite) {
          try { window.open(_onSite, '_blank', 'noopener'); }
          catch(e) { this._trail('open site failed: ' + _onShort); }
        }
        this.setState({ flow:'confirmed', verifyError:'' });
      },""",
"""      placeOrder: () => {
        // L'onglet doit naitre dans le geste : Safari bloque toute ouverture
        // lancee apres un appel reseau. On le cree vide, puis on le redirige
        // une fois la liste construite.
        let _w = null;
        try { _w = window.open('', '_blank'); } catch(e) { _w = null; }
        this._copyText(_onCartText);
        this.setState({ flow:'confirmed', verifyError:'' });
        this.handoffOnline(onlineItems, _onShort, _onSite, _w);
      },"""))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK   handoffOnline :", tpl.count("handoffOnline"))
print("   <div> %d/%d   <sc-if> %d/%d" % (mk.count("<div"), mk.count("</div>"),
                                          mk.count("<sc-if"), mk.count("</sc-if>")))
