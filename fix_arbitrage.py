import json, sys
P = "index.html"
src = open(P, encoding="utf-8").read()
i = src.find('"<!DOCTYPE'); tpl, end = json.JSONDecoder().raw_decode(src[i:])
head, tail = src[:i], src[i+end:]
if "_brandHist" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

E = []

E.append(("""  optionsInChat = async (need) => {""",
"""  // La memoire de marque du foyer, lue une fois par session. Elle ne
  // decide rien : elle annote. Le moteur garde la main sur les prix, le
  // foyer sur le choix.
  _loadBrandHist = async () => {
    if (this._bh) return this._bh;
    try {
      const token = await this.getToken();
      if (!token) return {};
      const r = await this._fetchT(this._RAILWAY + '/v1/history/brands',
        { headers: { 'Authorization': 'Bearer ' + token } });
      if (!r.ok) return {};
      const d = await r.json();
      this._bh = (d && d.needs) || {};
      return this._bh;
    } catch (e) { return {}; }
  };
  _histFor = (hist, need) => {
    const k = String(need || '').toLowerCase().replace(/\\([^)]*\\)/g, ' ')
      .replace(/[^a-z0-9 ]+/g, ' ').split(/\\s+/).filter(Boolean)
      .map(w => (w.length > 3 && w.endsWith('s') && !w.endsWith('ss'))
        ? w.slice(0, -1) : w).join(' ');
    return (hist || {})[k] || null;
  };
  optionsInChat = async (need) => {"""))

E.append(("""    let rows = [];
    try {
      await this.getGeolocation();""",
"""    let rows = [];
    const hist = await this._loadBrandHist();
    try {
      await this.getGeolocation();"""))

E.append(("""    this._pushChat({ role: 'astride', optionFor: need, options: rows,
      text: 'Here is what is on the shelf for ' + need + '. Nothing is chosen yet.' });""",
"""    // Les trois arbitrages de la note : l'habitude, le meilleur rapport,
    // l'economie maximale. Le prix vient du magasin, la preference d'un
    // comptage d'achats. Rien n'est redige par le modele.
    const h = this._histFor(hist, need);
    const usual = (h && h.level === 'repeated') ? String(h.usual || '') : '';
    const uLow = usual.toLowerCase();
    const prices = rows.map(p => Number(p.price) || 0).filter(v => v > 0);
    const cheapest = prices.length ? Math.min.apply(null, prices) : 0;
    let usualPrice = 0;
    rows.forEach(p => {
      if (uLow && String(p.brand || p.name || '').toLowerCase().indexOf(uLow) !== -1) {
        if (!usualPrice) usualPrice = Number(p.price) || 0;
      }
    });
    rows = rows.map(p => {
      const price = Number(p.price) || 0;
      const isUsual = !!(uLow &&
        String(p.brand || p.name || '').toLowerCase().indexOf(uLow) !== -1);
      const isCheapest = !!(cheapest && price === cheapest);
      const saves = (usualPrice && price < usualPrice)
        ? (usualPrice - price) : 0;
      return Object.assign({}, p, {
        _usual: isUsual, _cheapest: isCheapest,
        _saves: saves ? saves.toFixed(2) : '',
        _why: isUsual
          ? ('Your usual \\u00b7 bought ' + h.count + ' of ' + h.total + ' times')
          : (isCheapest ? 'Lowest price here' : ''),
      });
    });
    this._pushChat({ role: 'astride', optionFor: need, options: rows,
      text: usual
        ? ('Here is what is on the shelf for ' + need
           + '. You usually buy ' + usual + '. Nothing is chosen yet.')
        : ('Here is what is on the shelf for ' + need + '. Nothing is chosen yet.') });"""))

E.append(("""          image: p.image || '',
          hasImage: !!p.image,""",
"""          image: p.image || '',
          hasImage: !!p.image,
          why: p._why || '',
          hasWhy: !!p._why,
          whyBg: p._usual ? '#DCEFE5' : '#FBF1D8',
          whyFg: p._usual ? '#0B7A53' : '#8A6023',
          saves: p._saves ? ('\\u2212$' + p._saves + ' vs your usual') : '',
          hasSaves: !!p._saves,"""))

E.append(("""                            <div style="font-size:11.5px;font-weight:500;color:#8A9A92;margin-top:2px">{{ op.sub }}</div>""",
"""                            <div style="font-size:11.5px;font-weight:500;color:#8A9A92;margin-top:2px">{{ op.sub }}</div>
                            <sc-if value="{{ op.hasWhy }}" hint-placeholder-val="{{ false }}">
                              <span style="display:inline-block;margin-top:5px;background:{{ op.whyBg }};color:{{ op.whyFg }};font-size:10px;font-weight:700;letter-spacing:.2px;border-radius:6px;padding:2px 7px">{{ op.why }}</span>
                            </sc-if>
                            <sc-if value="{{ op.hasSaves }}" hint-placeholder-val="{{ false }}">
                              <div style="font-size:11px;font-weight:700;color:#0B7A53;margin-top:3px">{{ op.saves }}</div>
                            </sc-if>"""))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK")
for s in ("_loadBrandHist", "_histFor", "op.hasWhy", "op.hasSaves"):
    print("   %-16s %d" % (s, tpl.count(s)))
print("   <div> %d/%d   <sc-if> %d/%d   <sc-for> %d/%d" % (
  mk.count("<div"), mk.count("</div>"), mk.count("<sc-if"), mk.count("</sc-if>"),
  mk.count("<sc-for"), mk.count("</sc-for>")))
