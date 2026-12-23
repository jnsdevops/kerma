import json, sys
P = "index.html"
src = open(P, encoding="utf-8").read()
i = src.find('"<!DOCTYPE'); tpl, end = json.JSONDecoder().raw_decode(src[i:])
head, tail = src[:i], src[i+end:]
if "optionsInChat" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

E = []

E.append(("""      () => { if (d.intent === 'plan') this.planInChat(); });""",
"""      () => {
        if (d.intent === 'plan') this.planInChat();
        else if (d.intent === 'options' && d.option_for) {
          this.optionsInChat(d.option_for);
        }
      });"""))

E.append(("""  acceptChatChanges = (ix) => {""",
"""  // Le cas « ask » de la grille : plusieurs produits conviennent et rien
  // n'est choisi. On va chercher les vrais produits de l'enseigne - photos
  // et prix viennent d'elle, jamais du modele - et le foyer tranche.
  optionsInChat = async (need) => {
    this.setState({ chatBusy: true });
    let rows = [];
    try {
      await this.getGeolocation();
      const token = await this.getToken();
      const geo = this._geo || {};
      const params = new URLSearchParams({ q: need, limit: '6' });
      if (geo.lat) params.set('lat', geo.lat);
      if (geo.lng) params.set('lng', geo.lng);
      const r = await this._fetchT(
        this._RAILWAY + '/v1/products/search?' + params.toString(),
        { headers: { 'Authorization': 'Bearer ' + token } });
      if (r.ok) {
        const d = await r.json();
        rows = (d.products || []).filter(p => p && p.price).slice(0, 6);
      }
    } catch (e) { rows = []; }
    this.setState({ chatBusy: false });
    if (!rows.length) {
      this._pushChat({ role: 'astride',
        text: 'I could not get the shelf for \\u201C' + need + '\\u201D right now. '
            + 'That means I have no prices for it, not that it is unavailable.' });
      return;
    }
    this._pushChat({ role: 'astride', optionFor: need, options: rows,
      text: 'Here is what is on the shelf for ' + need + '. Nothing is chosen yet.' });
  };
  chooseOption = (ix, j) => {
    const m = (this.state.chat || [])[ix];
    const p = m && m.options && m.options[j];
    if (!p) return;
    const opt = { label: p.brand || p.name,
                  brand: (p.brand ? p.brand + ' \\u00b7 ' : '') + (p.size || ''),
                  price: '$' + Number(p.price || 0).toFixed(2),
                  store: (p.store || p.store_name || 'Kroger'),
                  best: false, image: p.image, source: 'kroger',
                  sourcedAt: Date.now() };
    const need = m.optionFor || p.name;
    const K = (n) => this._mergeKey(n);
    this.setState(s => {
      const items = (s.items || []).slice();
      const at = items.findIndex(it => it && K(it.name) === K(need));
      if (at >= 0) {
        // Plusieurs references pour UN besoin : elles deviennent des
        // candidats de cet article, la quantite ne bouge pas.
        const t = items[at];
        const opts = (t.options || []).concat([opt]);
        items[at] = Object.assign({}, t, { options: opts, chosen: opts.length - 1 });
      } else {
        const fresh = this.build(need, 1, true);
        fresh.options = [opt]; fresh.chosen = 0;
        items.push(fresh);
      }
      const chat = (s.chat || []).map((x, k) =>
        (k === ix) ? { ...x, options: null, picked: opt.label } : x);
      return { items, chat };
    }, () => {
      this.checkAvailability(); this._queueSave(); this._saveChat();
      if (this.state.flow === 'decision') this._replanAfterCorrection();
    });
  };
  acceptChatChanges = (ix) => {"""))

E.append(("""        hasChanges: !!(m.changes && m.changes.length),""",
"""        hasOptions: !!(m.options && m.options.length),
        optionList: (m.options || []).map((p, j) => ({
          name: String(p.name || '').slice(0, 70),
          sub: (p.brand ? p.brand + ' \\u00b7 ' : '') + (p.size || ''),
          price: '$' + Number(p.price || 0).toFixed(2),
          image: p.image || '',
          hasImage: !!p.image,
          choose: () => this.chooseOption(ix, j),
        })),
        wasPicked: !!m.picked,
        pickedLabel: m.picked ? ('Kept ' + m.picked) : '',
        hasChanges: !!(m.changes && m.changes.length),"""))

E.append(("""                    <sc-if value="{{ m.hasChanges }}" hint-placeholder-val="{{ false }}">""",
"""                    <sc-if value="{{ m.hasOptions }}" hint-placeholder-val="{{ false }}">
                      <div style="margin-top:11px;display:flex;flex-direction:column;gap:8px">
                        <sc-for list="{{ m.optionList }}" as="op" hint-placeholder-count="3">
                          <div style="display:flex;align-items:center;gap:11px;background:#FAF9F5;border:1px solid rgba(10,43,32,.1);border-radius:15px;padding:10px 11px">
                            <sc-if value="{{ op.hasImage }}" hint-placeholder-val="{{ true }}">
                              <img src="{{ op.image }}" style="width:46px;height:46px;border-radius:12px;object-fit:contain;background:#fff;flex:none" />
                            </sc-if>
                            <div style="flex:1;min-width:0">
                              <div style="font-size:13.5px;font-weight:600;color:#0A2B20;letter-spacing:-.2px;line-height:1.3">{{ op.name }}</div>
                              <div style="font-size:11.5px;font-weight:500;color:#8A9A92;margin-top:2px">{{ op.sub }}</div>
                            </div>
                            <div style="text-align:right;flex:none">
                              <div style="font-size:14px;font-weight:700;color:#0A2B20;font-variant-numeric:tabular-nums">{{ op.price }}</div>
                              <button onclick="{{ op.choose }}" style="margin-top:5px;background:#0B7A53;border-radius:9px;padding:6px 12px;font-size:12px;font-weight:700;color:#fff">Choose</button>
                            </div>
                          </div>
                        </sc-for>
                        <div style="font-size:11.5px;font-weight:500;color:#8A9A92">Prices from the store. Nothing is chosen, ordered or paid.</div>
                      </div>
                    </sc-if>
                    <sc-if value="{{ m.wasPicked }}" hint-placeholder-val="{{ false }}">
                      <div style="margin-top:9px;font-size:12px;font-weight:700;color:#0B7A53">{{ m.pickedLabel }}</div>
                    </sc-if>
                    <sc-if value="{{ m.hasChanges }}" hint-placeholder-val="{{ false }}">"""))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK")
for s in ("optionsInChat", "chooseOption", "m.hasOptions", "m.optionList"):
    print("   %-16s %d" % (s, tpl.count(s)))
print("   <div> %d/%d   <sc-if> %d/%d   <sc-for> %d/%d" % (
  mk.count("<div"), mk.count("</div>"), mk.count("<sc-if"), mk.count("</sc-if>"),
  mk.count("<sc-for"), mk.count("</sc-for>")))
