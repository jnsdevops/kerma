import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "planInChat" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

E = []

E.append((
"""    const rows = (d.intent === 'add_items') ? (d.proposed_items || []) : [];
    const said = d.reply || d.question || '';
    this._pushChat({ role: 'astride', text: said,
                     proposed: rows.length ? rows : null,
                     kind: d.intent || '' });
  };""",
"""    const rows = (d.intent === 'add_items') ? (d.proposed_items || []) : [];
    const said = d.reply || d.question || '';
    this._pushChat({ role: 'astride', text: said,
                     proposed: rows.length ? rows : null,
                     kind: d.intent || '' },
      () => { if (d.intent === 'plan') this.planInChat(); });
  };
  // Les options chiffrees viennent du meme /v1/optimize que l'ecran de
  // decision. Aucun chiffre n'est redige ici : ce sont les scenarios du
  // moteur, carburant et minutes compris.
  planInChat = async () => {
    if (!(this.state.items || []).length) {
      this._pushChat({ role: 'astride',
        text: 'Your list is empty, so there is nothing to price yet.' });
      return;
    }
    this.setState({ chatBusy: true });
    let data = null, why = '';
    try {
      await this.getGeolocation();
      if (!(this._geo && typeof this._geo.lat === 'number')) {
        this.setState({ chatBusy: false });
        this._pushChat({ role: 'astride',
          text: 'I need your location to know which stores you can actually reach. Turn it on and ask me again.' });
        return;
      }
      const token = await this.getToken();
      const r = await this._fetchT(this._RAILWAY + '/v1/optimize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
        body: JSON.stringify(this._kermaBody()) });
      if (r.ok) data = await r.json();
      else why = 'My pricing server answered ' + r.status + '.';
    } catch (e) { why = 'I could not reach my pricing server.'; }
    this.setState({ chatBusy: false });
    if (!data || !data.scenarios || !data.scenarios.length) {
      const msg = (data && data.context && data.context.no_plan_reason)
        || (data && data.astride_message) || why
        || 'I could not put a plan together right now.';
      this._pushChat({ role: 'astride', text: msg });
      return;
    }
    const money = (v) => (typeof v === 'number') ? ('$' + v.toFixed(2)) : '';
    const plans = data.scenarios.slice(0, 4).map(sc => ({
      id: sc.id || '',
      name: sc.name || sc.label || 'A plan',
      sub: sc.sub || '',
      total: money(sc.costs && sc.costs.total),
      minutes: (sc.costs && typeof sc.costs.total_minutes === 'number')
               ? (Math.round(sc.costs.total_minutes) + ' min') : '',
      stops: Array.isArray(sc.stores)
             ? (sc.stores.length + (sc.stores.length === 1 ? ' stop' : ' stops')) : '',
      recommended: !!sc.recommended,
    }));
    this.setState({ chatPlanResult: { scenarios: data.scenarios, context: data.context } });
    this._pushChat({ role: 'astride', kind: 'plan',
      text: data.astride_message || 'Here is what each option really costs, fuel and time included.',
      plans: plans });
  };
  // Ouvrir le plan depuis le fil, c'est entrer dans l'ecran de decision
  // existant - pas une seconde verite calculee ailleurs.
  openChatPlan = () => {
    const res = this.state.chatPlanResult;
    if (!res) { this.chooseInstore(); return; }
    const best = res.scenarios[0];
    const sc = (res.context && res.context.store_comparison) || null;
    this.setState({ flow: 'decision', planMode: 'instore', _apiResult: res,
      storeComparison: sc, subs: this._extractSubs(sc), subRefused: {},
      subsDone: false, packs: this._extractPacks(sc), packRefused: {},
      itemsCounted: (res.context && res.context.items_counted),
      itemsElsewhere: (res.context && res.context.items_elsewhere) || 0,
      pendingSaved: best ? best.saving : 0 });
  };"""))

E.append((
"""        wasAdded: !!m.added,""",
"""        hasPlans: !!(m.plans && m.plans.length),
        plans: (m.plans || []).map(pl => ({
          name: pl.name || '', sub: pl.sub || '',
          total: pl.total || '', minutes: pl.minutes || '', stops: pl.stops || '',
          isRec: !!pl.recommended,
          bg: pl.recommended ? '#FFFFFF' : '#FAF9F5',
          bd: pl.recommended ? '#0B7A53' : 'rgba(10,43,32,.12)',
          open: () => this.openChatPlan(),
        })),
        wasAdded: !!m.added,"""))

E.append((
"""                    <sc-if value="{{ m.wasAdded }}" hint-placeholder-val="{{ false }}">""",
"""                    <sc-if value="{{ m.hasPlans }}" hint-placeholder-val="{{ false }}">
                      <div style="margin-top:11px;display:flex;flex-direction:column;gap:8px">
                        <sc-for list="{{ m.plans }}" as="pl" hint-placeholder-count="3">
                          <button onclick="{{ pl.open }}" style="width:100%;text-align:left;background:{{ pl.bg }};border:1px solid {{ pl.bd }};border-radius:15px;padding:12px 13px">
                            <sc-if value="{{ pl.isRec }}" hint-placeholder-val="{{ false }}">
                              <div style="display:inline-block;background:#DCEFE5;color:#0B7A53;font-size:9.5px;font-weight:700;letter-spacing:.3px;text-transform:uppercase;border-radius:6px;padding:2px 7px;margin-bottom:6px">Recommended</div>
                            </sc-if>
                            <div style="display:flex;align-items:baseline;justify-content:space-between;gap:10px">
                              <span style="font-size:15px;font-weight:700;color:#0A2B20;letter-spacing:-.3px">{{ pl.name }}</span>
                              <span style="font-size:15px;font-weight:700;color:#0A2B20;font-variant-numeric:tabular-nums;flex:none">{{ pl.total }}</span>
                            </div>
                            <div style="font-size:12px;font-weight:500;color:#8A9A92;margin-top:2px">{{ pl.stops }} &#183; {{ pl.minutes }}</div>
                          </button>
                        </sc-for>
                        <div style="font-size:11.5px;font-weight:500;color:#8A9A92">Fuel and time included. Nothing is ordered or paid.</div>
                      </div>
                    </sc-if>
                    <sc-if value="{{ m.wasAdded }}" hint-placeholder-val="{{ false }}">"""))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois" % (n, tpl.count(a))); sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK")
for s in ("planInChat", "openChatPlan", "m.hasPlans", "pl.open", "chatPlanResult"):
    print("   %-18s %d" % (s, tpl.count(s)))
print("   <div> %d/%d   <sc-if> %d/%d   <sc-for> %d/%d" % (
  mk.count("<div"), mk.count("</div>"), mk.count("<sc-if"), mk.count("</sc-if>"),
  mk.count("<sc-for"), mk.count("</sc-for>")))
