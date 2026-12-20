import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "askAstride" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

A1 = """addTyped = () => {
    const v = this.state.typeInput.trim(); if (!v) return;
    this.setState(s => ({
      items: this._mergeItems([...s.items, this.build(v, 1, true)]),
      typeInput: '',
      justAdded: [v, ...(s.justAdded||[]).filter(x => x.toLowerCase() !== v.toLowerCase())].slice(0, 5),
    }), () => { this.checkAvailability(); this._queueSave(); });
  };"""

B1 = """addTyped = () => {
    const v = this.state.typeInput.trim(); if (!v) return;
    this.askAstride(v);
  };
  _addVerbatim = (v) => {
    this.setState(s => ({
      items: this._mergeItems([...s.items, this.build(v, 1, true)]),
      justAdded: [v, ...(s.justAdded||[]).filter(x => x.toLowerCase() !== v.toLowerCase())].slice(0, 5),
    }), () => { this.checkAvailability(); this._queueSave(); });
  };
  // Le foyer disait son besoin APRES avoir choisi un traitement : taper,
  // coller, photo, importer. Il dit d'abord, Kerma identifie ensuite.
  // La route ne modifie rien : elle propose, l'ecran confirme.
  askAstride = async (text) => {
    this.setState({ typeInput: '', askBusy: true, askReply: '',
                    askQuestion: '', askProposed: [], askIntent: '' });
    let d = null;
    try {
      const token = await this.getToken();
      if (token) {
        const r = await this._fetchT(this._RAILWAY + '/v1/ask', {
          method:'POST',
          headers:{ 'Content-Type':'application/json', 'Authorization':'Bearer ' + token },
          body: JSON.stringify({ text: text, screen: this.state.screen || '',
            items: (this.state.items||[]).map(i => i && i.name).filter(Boolean) })
        });
        if (r.ok) d = await r.json();
      }
    } catch (e) { d = null; }
    if (!d) {
      // Hors ligne, ou serveur muet : on ajoute ce qui a ete tape, mot pour
      // mot. Un ajout litteral vaut mieux qu'un besoin perdu.
      this.setState({ askBusy: false });
      this._addVerbatim(text);
      return;
    }
    const rows = (d.proposed_items || []);
    const sole = rows.length === 1 &&
      String(rows[0].name || '').trim().toLowerCase() === text.trim().toLowerCase();
    if (d.intent === 'add_items' && sole) {
      this.setState({ askBusy: false });
      this._addVerbatim(rows[0].name);
      return;
    }
    this.setState({ askBusy: false, askIntent: d.intent || '',
                    askReply: d.reply || '', askQuestion: d.question || '',
                    askProposed: (d.intent === 'add_items') ? rows : [] });
  };
  acceptProposed = () => {
    const rows = this.state.askProposed || [];
    if (!rows.length) { this.dismissAsk(); return; }
    this.setState(s => {
      let next = s.items;
      rows.forEach(r => {
        next = this._mergeItems([...next, this.build(r.name, r.qty || 1, true)]);
      });
      return { items: next, askProposed: [], askReply: '', askIntent: '' };
    }, () => { this.checkAvailability(); this._queueSave(); });
  };
  dismissAsk = () => this.setState({ askProposed: [], askReply: '',
                                     askQuestion: '', askIntent: '' });"""

DERIV = """    const _askRows = (Array.isArray(s.askProposed) ? s.askProposed : [])
      .map(r => ({ name: String((r && r.name) || ''),
                   qty: String((r && r.qty) || 1) }))
      .filter(r => r.name);
"""
A2 = "    const _swPair = s.swapPair || null;"
B2 = DERIV + A2

A3 = "askSwapWhat: !!_swPair,"
B3 = ("askBusy: !!s.askBusy,\n"
      "      askRows: _askRows, askHasProposed: _askRows.length > 0,\n"
      "      askAddLabel: 'Add ' + _askRows.length + ' item' + (_askRows.length === 1 ? '' : 's'),\n"
      "      askHasReply: !!s.askReply && _askRows.length === 0,\n"
      "      askReplyText: s.askReply || '',\n"
      "      askHasQuestion: !!s.askQuestion,\n"
      "      askQuestionText: s.askQuestion || '',\n"
      "      acceptProposed: this.acceptProposed, dismissAsk: this.dismissAsk,\n"
      "      " + A3)

CARDS = '''
          <sc-if value="{{ askBusy }}" hint-placeholder-val="{{ false }}">
          <div style="font-size:13px;color:#8A857D;padding:10px 2px 2px">Astride is reading that\\u2026</div>
          </sc-if>
          <sc-if value="{{ askHasProposed }}" hint-placeholder-val="{{ false }}">
          <div style="background:#F7F5EF;border-radius:14px;padding:14px;margin-top:10px">
            <div style="font-size:12.5px;color:#5F5A54;line-height:1.45;margin-bottom:8px">I read these. Nothing is on your list yet.</div>
            <sc-for list="{{ askRows }}" as="ar" hint-placeholder-count="3">
              <div style="display:flex;justify-content:space-between;gap:12px;padding:5px 0">
                <div style="font-size:14px;font-weight:600;color:#111110;text-transform:capitalize">{{ ar.name }}</div>
                <div style="font-size:13px;color:#8A857D;font-variant-numeric:tabular-nums">{{ ar.qty }}</div>
              </div>
            </sc-for>
            <button onclick="{{ acceptProposed }}" style="width:100%;height:44px;border-radius:12px;background:#0B7A53;font-size:14px;font-weight:700;color:#fff;margin-top:10px">{{ askAddLabel }}</button>
            <button onclick="{{ dismissAsk }}" style="width:100%;height:40px;border-radius:12px;background:transparent;font-size:13.5px;font-weight:600;color:#8A857D;margin-top:6px">Not these</button>
          </div>
          </sc-if>
          <sc-if value="{{ askHasReply }}" hint-placeholder-val="{{ false }}">
          <div style="background:#F7F5EF;border-radius:14px;padding:14px;margin-top:10px">
            <div style="font-size:14px;color:#2A2722;line-height:1.5">{{ askReplyText }}</div>
            <button onclick="{{ dismissAsk }}" style="width:100%;height:40px;border-radius:12px;background:transparent;font-size:13.5px;font-weight:600;color:#8A857D;margin-top:8px">Close</button>
          </div>
          </sc-if>
          <sc-if value="{{ askHasQuestion }}" hint-placeholder-val="{{ false }}">
          <div style="background:#F7F5EF;border-radius:14px;padding:14px;margin-top:10px">
            <div style="font-size:14px;font-weight:600;color:#111110;line-height:1.45">{{ askQuestionText }}</div>
            <button onclick="{{ dismissAsk }}" style="width:100%;height:40px;border-radius:12px;background:transparent;font-size:13.5px;font-weight:600;color:#8A857D;margin-top:8px">Close</button>
          </div>
          </sc-if>'''

A4 = '<button onclick="{{ addTyped }}" style="font-size:14px;font-weight:700;color:#0B7A53">Add</button>'

E = [("A1", A1, B1), ("A2", A2, B2), ("A3", A3, B3)]
for lab, a, b in E:
    if tpl.count(a) != 1:
        print("ERREUR: ancre %s trouvee %d fois - RIEN MODIFIE" % (lab, tpl.count(a)))
        sys.exit(1)
if tpl.count(A4) != 1:
    print("ERREUR: ancre A4 trouvee %d fois - RIEN MODIFIE" % tpl.count(A4)); sys.exit(1)

for lab, a, b in E:
    tpl = tpl.replace(a, b, 1)

k = tpl.index(A4)
k = tpl.index("</div>", k) + len("</div>")
tpl = tpl[:k] + CARDS + tpl[k:]

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit")
for s in ("askAstride", "_addVerbatim", "acceptProposed", "{{ askRows }}",
          "'/v1/ask'", "askHasQuestion"):
    print("   %-20s %d" % (s, tpl.count(s)))
print("   <div>   %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if> %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
print("   <sc-for> %d / %d" % (mk.count("<sc-for"), mk.count("</sc-for>")))
