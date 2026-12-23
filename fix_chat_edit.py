import json, sys
P = "index.html"
src = open(P, encoding="utf-8").read()
i = src.find('"<!DOCTYPE'); tpl, end = json.JSONDecoder().raw_decode(src[i:])
head, tail = src[:i], src[i+end:]
if "acceptChatChanges" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

E = []

E.append(("""                     proposed: rows.length ? rows : null,""",
          """                     proposed: rows.length ? rows : null,
                     changes: (d.proposed_changes && d.proposed_changes.length)
                              ? d.proposed_changes : null,"""))

E.append(("""  acceptChatProposed = (ix) => {""",
"""  // Retirer un article ou changer sa quantite depuis le fil. Comme pour
  // les ajouts : la bulle propose, le foyer confirme, et le plan n'est
  // rechiffre que s'il etait deja ouvert - on ne le jette pas a l'ecran
  // de decision sans qu'il l'ait demande.
  acceptChatChanges = (ix) => {
    const m = (this.state.chat || [])[ix];
    if (!m || !m.changes || !m.changes.length) return;
    const K = (n) => this._mergeKey(n);
    this.setState(s => {
      let items = (s.items || []).slice();
      m.changes.forEach(c => {
        const k = K(c.name);
        if (c.op === 'remove') {
          items = items.filter(it => K(it.name) !== k);
        } else if (c.op === 'qty') {
          items = items.map(it => (K(it.name) === k)
            ? Object.assign({}, it, { qty: c.qty, unit: c.unit || it.unit })
            : it);
        }
      });
      const chat = (s.chat || []).map((x, j) =>
        (j === ix) ? { ...x, changes: null, applied: m.changes.length } : x);
      return { items, chat };
    }, () => {
      this.saveList(); this._saveListLocal(); this._saveChat();
      if (this.state.flow === 'decision') this._replanAfterCorrection();
    });
  };
  acceptChatProposed = (ix) => {"""))

E.append(("""        hasOffer: !!m.offerText,""",
"""        hasChanges: !!(m.changes && m.changes.length),
        changeLabel: 'Apply ' + ((m.changes || []).length)
                     + (((m.changes || []).length === 1) ? ' change' : ' changes'),
        changeList: (m.changes || []).map(c => ({
          text: (c.op === 'remove')
            ? ('Remove ' + c.name)
            : (c.name + ' \\u2192 ' + c.qty + (c.unit ? (' ' + c.unit) : '')),
          color: (c.op === 'remove') ? '#A33A2C' : '#0A2B20',
        })),
        acceptChanges: () => this.acceptChatChanges(ix),
        wasApplied: !!m.applied,
        appliedLabel: m.applied
          ? (m.applied + ((m.applied === 1) ? ' change applied' : ' changes applied'))
          : '',
        hasOffer: !!m.offerText,"""))

E.append(("""                    <sc-if value="{{ m.hasOffer }}" hint-placeholder-val="{{ false }}">""",
"""                    <sc-if value="{{ m.hasChanges }}" hint-placeholder-val="{{ false }}">
                      <div style="margin-top:10px;padding-top:10px;border-top:1px solid rgba(10,43,32,.1)">
                        <sc-for list="{{ m.changeList }}" as="ch" hint-placeholder-count="2">
                          <div style="font-size:13.5px;font-weight:600;color:{{ ch.color }};padding:3px 0">{{ ch.text }}</div>
                        </sc-for>
                        <div style="font-size:11.5px;font-weight:500;color:#8A9A92;margin-top:6px">Nothing has changed yet.</div>
                        <button onclick="{{ m.acceptChanges }}" style="width:100%;margin-top:9px;background:#0B7A53;border-radius:12px;padding:11px;font-size:13.5px;font-weight:700;color:#fff">{{ m.changeLabel }}</button>
                      </div>
                    </sc-if>
                    <sc-if value="{{ m.wasApplied }}" hint-placeholder-val="{{ false }}">
                      <div style="margin-top:9px;font-size:12px;font-weight:700;color:#0B7A53">{{ m.appliedLabel }}</div>
                    </sc-if>
                    <sc-if value="{{ m.hasOffer }}" hint-placeholder-val="{{ false }}">"""))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK")
for s in ("acceptChatChanges", "m.hasChanges", "m.changeList", "m.wasApplied"):
    print("   %-20s %d" % (s, tpl.count(s)))
print("   <div> %d/%d   <sc-if> %d/%d   <sc-for> %d/%d" % (
  mk.count("<div"), mk.count("</div>"), mk.count("<sc-if"), mk.count("</sc-if>"),
  mk.count("<sc-for"), mk.count("</sc-for>")))
