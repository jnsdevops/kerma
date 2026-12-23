import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "addVerbatimFromChat" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

E = []

# 1. Render s'endort en formule gratuite : le reveil prend 30 a 60 s, et
#    /v1/ask n'avait que 15 s. D'ou « I couldn't reach my server ».
E.append((
"    const slow = /receipt\\/scan|receipt\\/reconcile|dish\\/ingredients|optimize|products\\//.test(url);",
"    const slow = /receipt\\/scan|receipt\\/reconcile|dish\\/ingredients|optimize|products\\/|v1\\/ask/.test(url);"))

# 2. Le fil part avec la question, et on n'ajoute plus rien tout seul.
E.append((
"""  askChat = async (text) => {
    this.setState({ chatBusy: true });
    let d = null;
    try {
      const token = await this.getToken();
      if (token) {
        const r = await this._fetchT(this._RAILWAY + '/v1/ask', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
          body: JSON.stringify({ text: text, screen: 'chat',
            items: (this.state.items || []).map(i => i && i.name).filter(Boolean) })
        });
        if (r.ok) d = await r.json();
      }
    } catch (e) { d = null; }
    this.setState({ chatBusy: false });
    if (!d) {
      this._pushChat({ role: 'astride',
        text: "I couldn't reach my server, so I added it to your list word for word. Nothing is lost." });
      this._addVerbatim(text);
      return;
    }""",
"""  askChat = async (text) => {
    this.setState({ chatBusy: true });
    // Le fil, sans le message qu'on envoie : il part a part.
    const history = (this.state.chat || []).slice(-12, -1)
      .filter(m => m && m.text)
      .map(m => ({ role: m.role === 'you' ? 'you' : 'astride', text: m.text }));
    let d = null;
    for (let attempt = 0; attempt < 2 && !d; attempt++) {
      try {
        const token = await this.getToken();
        if (!token) break;
        const r = await this._fetchT(this._RAILWAY + '/v1/ask', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
          body: JSON.stringify({ text: text, screen: 'chat', history: history,
            items: (this.state.items || []).map(i => i && i.name).filter(Boolean) })
        });
        if (r.ok) d = await r.json();
        else if (r.status < 500) break;
      } catch (e) { d = null; }
    }
    this.setState({ chatBusy: false });
    if (!d) {
      // Ajouter tout seul ce qu'elle n'a pas compris, c'etait decider a ta
      // place : « HELLO » est devenu un article. Elle propose, tu decides -
      // la regle vaut aussi quand elle est hors ligne.
      this._pushChat({ role: 'astride', offerText: text,
        text: "I couldn't reach my server. Nothing is on your list \\u2014 "
            + "tap below if you want it added exactly as you wrote it." });
      return;
    }"""))

# 3. Dire quand elle repond sans son modele, au lieu de laisser croire
#    que c'est elle qui parle.
E.append((
"""    this._pushChat({ role: 'astride', text: said,
                     proposed: rows.length ? rows : null,
                     kind: d.intent || '' },
      () => { if (d.intent === 'plan') this.planInChat(); });""",
"""    this._pushChat({ role: 'astride', text: said,
                     proposed: rows.length ? rows : null,
                     degraded: d.source === 'fallback',
                     kind: d.intent || '' },
      () => { if (d.intent === 'plan') this.planInChat(); });"""))

E.append((
"""  acceptChatProposed = (ix) => {""",
"""  addVerbatimFromChat = (ix) => {
    const m = (this.state.chat || [])[ix];
    if (!m || !m.offerText) return;
    this._addVerbatim(m.offerText);
    this.setState(s => ({
      chat: (s.chat || []).map((x, j) =>
        (j === ix) ? { ...x, offerText: null, added: 1 } : x)
    }), () => this._saveChat());
  };
  acceptChatProposed = (ix) => {"""))

E.append((
"""        hasPlans: !!(m.plans && m.plans.length),""",
"""        hasOffer: !!m.offerText,
        offerLabel: 'Add \\u201C' + String(m.offerText || '').slice(0, 28) + '\\u201D as written',
        acceptOffer: () => this.addVerbatimFromChat(ix),
        isDegraded: !!m.degraded,
        hasPlans: !!(m.plans && m.plans.length),"""))

E.append((
"""                    <sc-if value="{{ m.hasPlans }}" hint-placeholder-val="{{ false }}">""",
"""                    <sc-if value="{{ m.hasOffer }}" hint-placeholder-val="{{ false }}">
                      <button onclick="{{ m.acceptOffer }}" style="width:100%;margin-top:10px;background:#fff;border:1px solid rgba(10,43,32,.18);border-radius:12px;padding:10px;font-size:13px;font-weight:700;color:#0A2B20">{{ m.offerLabel }}</button>
                    </sc-if>
                    <sc-if value="{{ m.isDegraded }}" hint-placeholder-val="{{ false }}">
                      <div style="margin-top:9px;font-size:11.5px;font-weight:500;color:#8A9A92;line-height:1.4">I&#8217;m answering without my model right now, so I&#8217;m reading your words literally.</div>
                    </sc-if>
                    <sc-if value="{{ m.hasPlans }}" hint-placeholder-val="{{ false }}">"""))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK")
for s in ("addVerbatimFromChat", "m.hasOffer", "m.isDegraded", "history: history", "v1\\/ask"):
    print("   %-22s %d" % (s, tpl.count(s)))
print("   <div> %d/%d   <sc-if> %d/%d" % (
  mk.count("<div"), mk.count("</div>"), mk.count("<sc-if"), mk.count("</sc-if>")))
