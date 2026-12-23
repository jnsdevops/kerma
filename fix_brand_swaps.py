import json, sys
P = "index.html"
src = open(P, encoding="utf-8").read()
i = src.find('"<!DOCTYPE'); tpl, end = json.JSONDecoder().raw_decode(src[i:])
head, tail = src[:i], src[i+end:]
if "rememberSwaps" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

E = []

E.append(("  _sendSub = async (need, outcome, attribute) => {",
"""  // Les changements de marque constates sur le ticket. _sendSub exige que
  // le besoin soit dans state.subs — les substitutions proposees AVANT la
  // course. Un changement decide en rayon n'y est pas : il lui faut sa
  // propre voie.
  rememberSwaps = async (remember) => {
    const swaps = ((this.state.reconcile && this.state.reconcile.lines) || [])
      .filter(l => l && l.brand_changed);
    this.setState({ swapAnswered: true });
    // « Juste cette fois » n'enseigne rien : un achat isole est un signal,
    // pas une preference. Ne rien ecrire est ici le comportement correct.
    if (!remember || !swaps.length) return;
    try {
      const token = await this.getToken();
      if (!token) return;
      for (const l of swaps.slice(0, 12)) {
        const need = l.need || l.name;
        const meta = this._metaForFn ? (this._metaForFn(need) || {}) : {};
        await this._fetchT(this._RAILWAY + '/v1/substitutions/decide', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json',
                     'Authorization': 'Bearer ' + token },
          body: JSON.stringify({
            need: String(need),
            offered: String(l.brand_bought || l.name),
            outcome: 'accepted',
            changes: [{ attribute: 'brand' }],
            category: (meta.aisle && meta.aisle !== 'Other') ? meta.aisle : '',
            store: this.state.recStoreSeen || '',
          }),
        });
      }
    } catch (e) { /* un apprentissage perdu ne casse pas la course */ }
  };
  _sendSub = async (need, outcome, attribute) => {"""))

E.append(("      recLines: ((s.reconcile && s.reconcile.lines) || [])",
"""      // Un changement de marque au meme prix a le statut « match » et
      // serait invisible dans recLines, qui ecarte ce statut. Il se lit
      // donc a part, quel que soit l'ecart de prix.
      ..(function(){ return {}; })(),
      recLines: ((s.reconcile && s.reconcile.lines) || [])"""))

E.append(("      hasReconcile: !!s.reconcile,",
"""      hasReconcile: !!s.reconcile,
      hasSwaps: (((s.reconcile && s.reconcile.lines) || [])
        .filter(l => l && l.brand_changed).length > 0) && !s.swapAnswered,
      swapSentence: (() => {
        const sw = ((s.reconcile && s.reconcile.lines) || [])
          .filter(l => l && l.brand_changed);
        if (!sw.length) return '';
        const bits = sw.slice(0, 3).map(l =>
          (l.brand_bought || '?') + ' instead of ' + (l.brand_expected || '?'));
        const tail = (sw.length > 3) ? (', and ' + (sw.length - 3) + ' more') : '';
        return 'You chose ' + bits.join(', ') + tail + '.';
      })(),
      swapRows: ((s.reconcile && s.reconcile.lines) || [])
        .filter(l => l && l.brand_changed)
        .slice(0, 6)
        .map(l => ({
          need: String(l.need || l.name || ''),
          from: String(l.brand_expected || '?'),
          to: String(l.brand_bought || '?'),
        })),
      rememberSwaps: () => this.rememberSwaps(true),
      swapOnce: () => this.rememberSwaps(false),"""))

E.append(("""          <sc-if value="{{ hasRecLines }}" hint-placeholder-val="{{ false }}">""",
"""          <sc-if value="{{ hasSwaps }}" hint-placeholder-val="{{ false }}">
          <div style="background:#fff;border:1px solid rgba(10,43,32,.1);border-radius:20px;padding:17px 18px;margin-top:11px">
            <div style="font-size:14.5px;font-weight:700;color:#0A2B20;letter-spacing:-.2px">You bought what you needed</div>
            <div style="font-size:13px;color:#6E7D76;line-height:1.5;margin-top:4px">{{ swapSentence }} Your needs were met &#8212; these are brand changes, not extra items.</div>
            <div style="margin-top:12px;padding-top:11px;border-top:1px solid rgba(10,43,32,.07)">
              <sc-for list="{{ swapRows }}" as="sw" hint-placeholder-count="2">
                <div style="display:flex;align-items:baseline;gap:7px;padding:4px 0">
                  <span style="font-size:13.5px;font-weight:600;color:#0A2B20;flex:1;min-width:0">{{ sw.need }}</span>
                  <span style="font-size:12.5px;font-weight:500;color:#8A9A92">{{ sw.from }} &#8594; <b style="font-weight:700;color:#0A2B20">{{ sw.to }}</b></span>
                </div>
              </sc-for>
            </div>
            <div style="font-size:12.5px;font-weight:600;color:#4A463F;margin-top:12px">Remember these brands for next time?</div>
            <div style="display:flex;gap:8px;margin-top:9px">
              <button onclick="{{ rememberSwaps }}" style="flex:1;background:#0B7A53;border-radius:12px;padding:11px;font-size:13.5px;font-weight:700;color:#fff">Yes, remember</button>
              <button onclick="{{ swapOnce }}" style="flex:1;background:#F1EFE9;border-radius:12px;padding:11px;font-size:13.5px;font-weight:600;color:#4A463F">Just this time</button>
            </div>
          </div>
          </sc-if>
          <sc-if value="{{ hasRecLines }}" hint-placeholder-val="{{ false }}">"""))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK")
for s in ("rememberSwaps", "swapRows", "hasSwaps", "swapSentence"):
    print("   %-16s %d" % (s, tpl.count(s)))
print("   <div> %d/%d   <sc-if> %d/%d   <sc-for> %d/%d" % (
  mk.count("<div"), mk.count("</div>"), mk.count("<sc-if"), mk.count("</sc-if>"),
  mk.count("<sc-for"), mk.count("</sc-for>")))
